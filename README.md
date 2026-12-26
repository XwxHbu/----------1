
# 助农问诊智能种植顾问

面向种植农户的智能体问诊应用：**拍照识病 · 语音提问 · 方案朗读**。农户上传或拍摄病虫害叶片照片，由多模态大模型识别病害并给出用药 / 护理方案；可通过文字或语音提问，智能体结合天气、农资价格工具给出口语化建议；回答支持语音朗读，适配不便阅读文字的农户。问诊记录与会话历史可回看、导出、分享与导入。

## 功能特性

- **叶片病害识别**：上传图片或摄像头拍照，多模态模型输出病害名称、症状、用药方案，自动保存为问诊记录
- **智能问诊对话**：流式打字机回答，回答简洁口语化，适合语音朗读
- **Function Calling 工具**：
  - `get_weather`：调用彩云天气实时接口，返回天气、气温、湿度、风力与喷药建议
  - `get_pesticide_price`：在本地参考价表中查询农药价格区间与说明
- **双通道语音识别**：浏览器 Web Speech API（长按语音转文字）+ 本地 Qwen3-ASR（OpenVINO）录音转写
- **语音朗读**：浏览器 speechSynthesis 中文朗读最新回答，可随时停止
- **历史记录管理**：会话 / 消息 / 问诊记录的保存、查看、删除；导出 Markdown / TXT / JSON、复制通用对话文本、生成本地分享链接、导入对话
- **模型路由**：云端优先、本地 Ollama 兜底，云端失败进入冷却后重试；前端可切换云端 / 本地模型

## 技术栈

| 层次 | 选型 |
| --- | --- |
| 后端 | Python + FastAPI + Uvicorn，httpx 调用大模型，pydantic-settings 配置 |
| 大模型 | 云端 Moonshot Kimi（OpenAI 兼容接口），本地 Ollama 兜底 |
| 智能体 | Function Calling 工具调用编排（天气、农资价格） |
| 语音 | Web Speech API + 本地 Qwen3-ASR（OpenVINO）；浏览器 speechSynthesis TTS |
| 视觉 | 多模态大模型，图片 base64 上传 |
| 数据库 | SQLite + SQLModel（会话、问诊记录、消息三张表） |
| 前端 | 原生 HTML / CSS / JavaScript，聊天式交互 |
| 测试 | pytest（云端失效兜底本地模型路由用例） |

## 目录结构

```
.
├── app/
│   ├── main.py              # 应用入口：生命周期、路由注册、静态托管、后台 ASR 启动
│   ├── config.py            # 集中配置（.env）
│   ├── dependencies.py      # 依赖注入，全局单例 LLM 路由
│   ├── api/                 # 路由：chat / records / vision / asr
│   ├── core/               # LLM 路由（云端优先本地兜底）、统一异常处理
│   ├── services/            # 智能体编排、视觉、ASR、TTS 占位、数据 CRUD
│   ├── tools/               # Function Calling 工具 + 本地 ASR 服务
│   ├── db/                  # SQLModel engine / session / 建表
│   ├── models/              # 数据表模型
│   └── schemas/             # 请求响应模型（部分占位）
├── frontend/                # 原生前端：index.html / app.js / style.css
├── tests/                   # pytest 用例
├── docs/                    # SDD 规范文档（规格说明书、技术设计、任务清单）
├── docker-compose.yml       # Ollama 服务（端口 11434）
├── requirements.txt
└── .env.example             # 配置样例（.env 不入库）
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`，填写云端模型地址 / API Key / 模型、本地 Ollama 地址与模型、彩云天气 Token 等：

```bash
cp .env.example .env
```

### 3. 启动服务

方式一（推荐，直接运行入口，同时拉起本地 ASR 后台线程）：

```bash
python app/main.py
```

方式二（Uvicorn 启动主服务）：

```bash
uvicorn app.main:app --reload
```

- 前端页面：<http://127.0.0.1:8003/>
- 接口文档（Swagger）：<http://127.0.0.1:8003/docs>
- 本地 ASR 服务：`127.0.0.1:7861`（随主服务后台启动）

### 4. 本地模型（可选）

使用 Docker Compose 启动 Ollama：

```bash
docker-compose up -d
```

在 Ollama 中拉取本地文本 / 视觉模型后，在 `.env` 中配置 `LOCAL_MODEL`、`LOCAL_VISION_MODEL`。

## 主要接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/chat` | 非流式智能体回答 |
| POST | `/chat/stream` | 流式回答（打字机分块） |
| POST | `/diagnose/image` | 上传叶片图片，识别病害并保存问诊记录 |
| POST | `/asr` | 上传音频，本地 ASR 转写为文字 |
| GET/POST/DELETE | `/records`、`/records/{id}` | 问诊记录增查删 |
| GET/POST/DELETE | `/conversations`、`/conversations/{id}` | 会话增查删 |
| GET/POST | `/messages` | 消息列表与新增 |
| GET | `/conversations/{id}/export?fmt=markdown\|txt\|json` | 导出会话 |
| POST | `/conversations/import` | 导入对话 |

## 测试

```bash
pytest tests/
```

用例验证云端返回 5xx 时自动兜底本地模型、调用顺序与云端健康状态标记。

## 运行边界说明

- TTS 朗读当前由浏览器语音合成完成，后端 `tts_service.py` 为预留占位模块；
- 农资价格为本地静态参考价表，未对接实时行情；
- 本地 ASR 依赖本机 OpenVINO 模型目录与 CPU/NPU 运行环境；
- 完整演示前需确认云端 Key、Ollama 模型、本地 ASR 模型目录已就绪。

## 团队分工

- **后端 + 智能体**：项目骨架、模型路由兜底、Function Calling 工具、智能体编排、数据模型与 CRUD、ASR / 视觉后端、配置与测试
- **前端 + 语音视觉对接**：聊天界面、拍照录音与 ASR 对接、历史记录与导出分享导入、模型切换开关、输入交互优化
