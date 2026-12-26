# 助农问诊智能种植顾问 · 技术设计文档（SDD-02）

## 1. 总体架构

### 1.1 分层结构
```
浏览器前端（HTML / CSS / JS）
  │  聊天交互、摄像头拍照、录音与转写、语音朗读、历史导出/分享/导入
  ▼
FastAPI 后端（app/）
  ├─ api 层：chat / records / vision / asr 路由
  ├─ core 层：LLM 路由（云端优先 + 本地兜底）、统一异常处理
  ├─ services 层：智能体编排、视觉识别、ASR、TTS 占位、数据 CRUD
  ├─ tools 层：Function Calling 工具（天气、农资价格）、本地 ASR CLI 服务
  ├─ db 层：SQLModel engine / session / 建表
  └─ models / schemas：数据表模型与请求响应模型
  ▼
外部依赖
  ├─ 云端 Moonshot Kimi（文本 + 多模态，OpenAI 兼容接口）
  ├─ 本地 Ollama（兜底文本 / 视觉模型）
  ├─ 本地 Qwen3-ASR（OpenVINO，独立 FastAPI 服务，端口 7861）
  └─ 彩云天气实时接口（按城市经纬度查询）
```

### 1.2 运行进程
- 主服务：Uvicorn 启动 `app.main:app`，监听 `127.0.0.1:8003`，同时挂载 `frontend/` 静态页面；
- 本地 ASR 服务：主服务启动时以后台线程拉起 `app.tools.asr_cli:app`，监听 `127.0.0.1:7861`，就绪后 `/asr` 可用；
- 启动流程：`lifespan` 内执行 `init_db()` 建表 → 注册四类路由 → 挂载静态前端 → 后台启动 ASR。

## 2. 模块划分与职责

| 目录 / 文件 | 职责 | 关键类 / 函数 |
| --- | --- | --- |
| `app/main.py` | 应用入口、生命周期、路由注册、静态托管、后台 ASR 启动 | `lifespan`、`start_asr_background`、`main` |
| `app/config.py` | 集中配置（pydantic-settings），读取 `.env`，云端 / 本地 / ASR / 天气 / 数据库参数 | `Settings` |
| `app/dependencies.py` | 依赖注入，全局单例 LLM 路由 | `get_router`、`get_settings` |
| `app/core/router.py` | LLM 路由：云端优先、本地兜底、冷却重试、SSE 流式迭代 | `LLMRouter.chat / chat_stream / _local_chat / _iter_sse` |
| `app/core/exceptions.py` | HTTPException 统一转为 JSON 响应 | `http_exception_handler` |
| `app/services/agent_service.py` | 智能体编排：组装系统提示、发起 Function Calling 循环、回收工具结果后生成最终回答（支持流式） | `AgentService.run / run_stream / _handle_tools` |
| `app/services/vision_service.py` | 多模态视觉识别：图片 base64 编码、调用视觉模型、提取病害三字段 | `VisionService.identify`、`extract_three_fields` |
| `app/services/asr_service.py` | 转写请求转发到本地 ASR 服务 | `ASRService.transcribe` |
| `app/services/tts_service.py` | TTS 后端预留占位（当前朗读由浏览器端完成） | — |
| `app/services/db_service.py` | 问诊记录、会话、消息的增删改查 | `create_diagnosis`、`add_message`、`list_messages` 等 |
| `app/tools/weather.py` | 查天气工具：彩云天气实时接口，返回天气 / 温度 / 湿度 / 风力 / 喷药建议 | `get_weather` |
| `app/tools/pesticide_price.py` | 查农资价格工具：本地参考价表查询 | `get_pesticide_price` |
| `app/tools/asr_cli.py` | 本地 Qwen3-ASR 独立服务，`/transcribe` 接收音频返回文本 | `transcribe` |
| `app/tools/__init__.py` | 工具注册表：工具 schema 列表与名称到函数的映射 | `TOOL_SCHEMAS`、`TOOL_REGISTRY` |
| `app/api/chat.py` | 对话接口：非流式 `/chat`、流式 `/chat/stream` | `chat`、`chat_stream` |
| `app/api/vision.py` | 图片问诊接口 `/diagnose/image`，解析三字段并落库 | `diagnose_image`、`_parse_fields` |
| `app/api/records.py` | 记录 / 会话 / 消息 CRUD 与导出、导入 | 各路由处理函数 |
| `app/api/asr.py` | 语音转写接口 `/asr` | `transcribe` |

## 3. 数据模型（SQLite + SQLModel）

### 3.1 数据表
| 表 | 字段 | 说明 |
| --- | --- | --- |
| `conversation` 会话 | `id`(主键)、`title`、`created_at`、`updated_at` | 一次对话会话 |
| `diagnosisrecord` 问诊记录 | `id`(主键)、`image_path`、`disease`、`crop`、`symptoms`、`treatment`、`created_at` | 一次叶片识别诊断结果 |
| `chatmessage` 消息 | `id`(主键)、`conversation_id`(外键→conversation.id)、`record_id`(外键→diagnosisrecord.id)、`role`、`content`、`image_url`、`created_at` | 对话中的用户 / 助手消息 |

### 3.2 关系
- 一个会话包含多条消息（`chatmessage.conversation_id` → `conversation.id`）；
- 一条消息可关联一条问诊记录（`chatmessage.record_id` → `diagnosisrecord.id`）；
- 会话删除时，其下消息一并删除（`db_service.delete_conversation`）。

## 4. 接口定义

### 4.1 对话
| 方法 | 路径 | 入参 | 出参 | 说明 |
| --- | --- | --- | --- | --- |
| POST | `/chat` | `messages: list[dict]`、`record_id?`、`use_cloud?` | 模型消息对象 | 非流式智能体回答 |
| POST | `/chat/stream` | 同上 | `text/plain` 流式分块 | 流式打字机输出，响应头关闭缓存与缓冲 |

### 4.2 视觉识别
| 方法 | 路径 | 入参 | 出参 | 说明 |
| --- | --- | --- | --- | --- |
| POST | `/diagnose/image` | `file`(图片)、`use_cloud`(表单) | `record_id`、`disease`、`symptoms`、`treatment`、`description` | 多模态识别并保存问诊记录 |

### 4.3 语音识别
| 方法 | 路径 | 入参 | 出参 | 说明 |
| --- | --- | --- | --- | --- |
| POST | `/asr` | `file`(音频) | `text` | 转发本地 Qwen3-ASR 转写 |

### 4.4 记录 / 会话 / 消息
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/records` | 问诊记录列表（最新在前） |
| POST | `/records` | 新增问诊记录 |
| GET | `/records/{record_id}` | 查看单条记录，不存在返回 404 |
| DELETE | `/records/{record_id}` | 删除记录，不存在返回 404 |
| GET | `/conversations` | 会话列表（按更新时间倒序） |
| POST | `/conversations` | 新建会话 |
| POST | `/conversations/import` | 导入对话（标题取首条用户消息前 20 字） |
| GET | `/conversations/{conv_id}/export?fmt=markdown\|txt\|json&message_ids=` | 导出会话，支持所选消息 |
| DELETE | `/conversations/{conv_id}` | 删除会话及其消息 |
| GET | `/messages?record_id=&conversation_id=&limit=` | 消息列表，可按记录 / 会话过滤 |
| POST | `/messages` | 新增消息，用户消息自动派生会话标题 |

## 5. 关键设计说明

### 5.1 智能体 Function Calling 流程
1. 组装系统提示（顾问人设 + 当前日期 + 工具使用约束）；
2. 携带工具 schema 列表请求模型，`tool_choice=auto`；
3. 若模型返回 `tool_calls`，按名称从 `TOOL_REGISTRY` 取函数执行，把工具结果以 `role=tool` 追加到消息；
4. 再次请求模型生成最终回答；流式接口在工具调用完成后逐块产出回答。

### 5.2 模型路由与降级
- 默认云端优先：云端请求成功即返回；连接错误 / 超时 / 4xx 5xx 标记云端不可用并兜底本地；
- 云端失败进入冷却（`cooldown_seconds`，默认 30 秒），冷却结束后重新允许云端；
- `use_cloud=True/False` 可强制云端 / 本地；强制云端失败时也回退本地；
- 云端与本地均失败时返回 503"当前服务繁忙，请稍后重试"。

### 5.3 视觉结果解析
视觉模型返回文本后，按"病害名称 / 症状 / 用药方案"标签正则提取三字段，过滤思考过程与编号行；提取不到时保留首行与后续文本作为描述；用药方案缺失时补充通用安全用药提示。

### 5.4 语音双通道
- 文字模式长按输入框：调用浏览器 `SpeechRecognition`（zh-CN），识别结果填入输入框；
- 语音模式按住录音：`MediaRecorder` 录制 webm，前端解码为 16kHz 单声道 WAV，上传 `/asr`，由本地 Qwen3-ASR 转写后自动发送。

## 6. 部署与运行

### 6.1 本地运行
```bash
pip install -r requirements.txt
# 方式一：直接运行入口（同时拉起本地 ASR 后台线程，推荐）
python app/main.py
# 方式二：Uvicorn 启动主服务
uvicorn app.main:app --reload
# 主服务 http://127.0.0.1:8003 ，接口文档 /docs ，前端 /
```

### 6.2 配置项（`.env`，不入库）
云端（Kimi）基础地址 / API Key / 模型 / 视觉模型 / 超时；本地 Ollama 基础地址 / 模型 / 视觉模型 / 超时；本地 ASR 地址与模型 ID；彩云天气 Token；数据库地址；冷却秒数。样例见仓库 `.env.example`。

### 6.3 配套
- `docker-compose.yml`：提供 Ollama 服务（端口 11434）；
- `tests/test_router.py`：pytest 用例验证云端 5xx 时兜底本地模型、调用顺序与云端健康状态。
