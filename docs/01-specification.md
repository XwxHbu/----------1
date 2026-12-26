
# 助农问诊智能种植顾问 · 规格说明书

## 1. 项目概述

### 1.1 项目名称
助农问诊智能种植顾问

### 1.2 背景与目标
面向缺少专业农技指导的种植农户，围绕"拍照识病 → 问诊解答 → 语音朗读"的真实使用场景：

- 农户拍摄或上传病虫害叶片照片，系统通过多模态大模型识别病害并给出用药 / 护理方案；
- 农户可用文字或语音提问，智能体结合 Function Calling 工具（天气、农资价格）给出口语化建议；
- 回答可由语音合成朗读，适配不识字、不便阅读文字的农户；
- 问诊记录、对话消息与会话历史持久化保存，支持回看、导出、分享与导入。

### 1.3 技术栈概览

| 层次 | 技术选型 |
| --- | --- |
| 后端框架 | Python + FastAPI，Uvicorn 运行 |
| 大模型对接 | 云端 Moonshot Kimi（OpenAI 兼容 `/chat/completions`），本地 Ollama 兜底 |
| 智能体 | Function Calling 工具调用编排（工具：查天气、查农资价格） |
| 语音识别 ASR | 浏览器 Web Speech API（长按语音转文字）+ 本地 Qwen3-ASR（OpenVINO，独立服务）双通道 |
| 语音合成 TTS | 浏览器 speechSynthesis 朗读回答 |
| 视觉识别 | 多模态大模型上传图片（base64），返回病害名称 / 症状 / 用药方案 |
| 数据库 | SQLite + SQLModel |
| 前端 | 原生 HTML / CSS / JavaScript，聊天式交互界面 |
| 测试 | pytest（云端失效兜底本地模型的路由测试） |

## 2. 功能需求清单

| 编号 | 功能模块 | 需求描述 | 对应代码 |
| --- | --- | --- | --- |
| F1 | 叶片图片识别 | 上传或摄像头拍照后，多模态模型识别病害，输出病害名称、症状、用药方案，并存为问诊记录 | `app/api/vision.py`、`app/services/vision_service.py` |
| F2 | 智能问诊对话 | 文字 / 语音输入问题，智能体生成口语化建议；支持流式打字机输出 | `app/api/chat.py`、`app/services/agent_service.py` |
| F3 | Function Calling 工具 | 询问天气时调用 `get_weather`（彩云天气实时数据）；询问农资价格时调用 `get_pesticide_price`（参考价表） | `app/tools/weather.py`、`app/tools/pesticide_price.py` |
| F4 | 语音识别输入 | 双通道：长按输入框走浏览器语音识别；语音模式按住录音，转 WAV 后上传后端本地 ASR 服务转写 | `app/api/asr.py`、`app/services/asr_service.py`、`app/tools/asr_cli.py`、`frontend/app.js` |
| F5 | 语音朗读 TTS | 点击"朗读回答"由浏览器语音合成朗读最新回答，可停止 | `frontend/app.js`（speakBtn） |
| F6 | 历史记录管理 | 会话、消息、问诊记录的保存、列表查看、删除；支持导出 Markdown / TXT / JSON、生成本地分享链接、导入对话 | `app/api/records.py`、`app/services/db_service.py`、`frontend/app.js` |
| F7 | 模型路由与切换 | 默认云端优先、本地 Ollama 兜底；前端"智能搜索"开关可强制云端 / 本地；云端失败进入冷却后重试 | `app/core/router.py`、`app/config.py` |

## 3. 用户故事与验收标准（Given-When-Then）

### US-01 拍照识病
- **Given** 农户在首页准备好一张清晰的病虫害叶片照片；
- **When** 上传图片（或摄像头拍照）并提交问诊；
- **Then** 系统调用多模态识别，页面展示病害名称、症状与用药方案，后端生成一条问诊记录并可在历史中回看。

### US-02 文字问诊并获得建议
- **Given** 农户已进入对话界面；
- **When** 输入种植问题并发送；
- **Then** 智能体生成回答并以流式方式逐字显示；回答保存为助手消息，可在会话历史中查看。

### US-03 语音提问
- **Given** 农户不方便打字；
- **When** 长按输入框说话（浏览器语音识别），或切换语音模式按住录音后松手；
- **Then** 语音被转写为文字填入输入框或直接作为提问发送，后续问诊流程与文字提问一致。

### US-04 天气查询
- **Given** 农户询问"今天天气怎么样、适不适合打药"；
- **When** 智能体判断需要天气信息；
- **Then** 调用 `get_weather` 工具获取实时天气、气温、湿度、风力及喷药建议，再结合结果组织回答；未配置天气 Token 时返回可理解的提示。

### US-05 农资价格查询
- **Given** 农户询问某农药价格；
- **When** 智能体判断需要价格信息；
- **Then** 调用 `get_pesticide_price` 工具返回参考价格区间与说明；表中无对应农药时提示未找到。

### US-06 朗读回答
- **Given** 界面已有一条助手回答；
- **When** 点击"朗读回答"；
- **Then** 浏览器语音合成用中文朗读该回答；点击"停止"可中断朗读。

### US-07 历史回看与导出
- **Given** 系统中已有若干会话与问诊记录；
- **When** 农户打开侧边历史列表、查看某条会话，或选择消息导出为 Markdown / TXT / JSON；
- **Then** 历史消息正确加载；所选消息按所选格式导出为文件，也可复制为通用对话文本或生成本地分享链接。

## 4. 非功能需求

| 类别 | 要求 |
| --- | --- |
| 可靠性 | 云端模型不可用时自动兜底本地 Ollama；云端失败后进入冷却期，冷却结束重新尝试云端 |
| 安全 | `.env` 不入库（已在 `.gitignore`），API Key、天气 Token 等敏感信息不进入 Git 历史；前端渲染前对文本做转义 |
| 可运行性 | 提供 `requirements.txt`、启动命令与 Docker Compose（Ollama 服务）；本地 ASR 以独立后台线程方式随主服务启动 |
| 可维护性 | 后端按 `api / core / db / models / schemas / services / tools` 分层，职责单一 |

## 5. 边界与当前实现说明（如实记录）

- TTS 朗读当前由浏览器语音合成完成，后端 `tts_service.py` 为预留占位模块；
- 农资价格工具为本地静态参考价表，未对接实时行情；
- 本地 ASR 依赖本机 OpenVINO 模型目录与 CPU/NPU 运行环境；
- `app/schemas/` 下部分请求响应模型文件为占位，参数校验主要在 api 层内嵌 Pydantic BaseModel 完成；
- 云端模型与本地 Ollama 需在 `.env` 中完成对应配置后方可完整演示。
