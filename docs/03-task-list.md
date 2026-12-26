# 助农问诊智能种植顾问 · 任务清单与实施跟踪（SDD-03）
# 1. 任务拆解总表

| 任务 ID | 任务 | 负责人（推断） | 主要代码位置 | 状态 | 关联提交 |
| --- | --- | --- | --- | --- | --- |
| T-01 | 项目骨架与依赖初始化 | 后端 XwxHbu | `requirements.txt`、`app/`、`frontend/` 目录结构、`.gitignore`、README | 已完成 | `aa7af4b` Initial commit；`dfc6995` chore: 初始化项目结构 |
| T-02 | LLM 路由：云端优先、本地兜底、冷却重试 | 后端 XwxHbu | `app/core/router.py`、`app/config.py`、`app/dependencies.py`、`app/core/exceptions.py`、`tests/test_router.py` | 已完成 | `474c3f5` feat(router): 云端优先本地兜底 [T-02]；`a79c634` 更改后的云端优先本地兜底；`f5f76e6` 修复访问云端模型失效问题 |
| T-03 | Function Calling 工具：农资价格查询 | 后端 XwxHbu | `app/tools/pesticide_price.py` | 已完成 | `0039a6a` 查农资价格的工具 |
| T-04 | Function Calling 工具：天气查询（彩云天气） | 后端 XwxHbu | `app/tools/weather.py` | 已完成 | `695657c` 查天气；`cb2de4d` index on backend；`f13880a` 更新数据来源 |
| T-05 | 智能体编排：工具调用循环与流式回答 | 后端 XwxHbu | `app/services/agent_service.py`、`app/tools/__init__.py`、`app/api/chat.py` | 已完成 | `953eeb7` feat: 完成 agent 函数调用编排 |
| T-06 | 数据库模型与问诊记录 / 消息 CRUD | 后端 XwxHbu | `app/models/`、`app/db/`、`app/services/db_service.py`、`app/api/records.py` | 已完成 | `349ba33` feat(db): 问诊记录与消息 CRUD；`23987ca` 修正 .gitignore 并补全 models；`82a4b45` 添加保存历史记录功能 |
| T-07 | 叶片病害识别（视觉）后端 | 后端 XwxHbu / 前端 qxqxqx1 | `app/services/vision_service.py`、`app/api/vision.py` | 已完成 | `7f4ce30` feat(vision): 叶片病害识别；`ced9520` 识别解析优化；`bb69fb2` 回退解析优化；`6f89ec6` 本地 ASR 与视觉识别修复 |
| T-08 | 语音识别后端与本地 ASR 服务 | 后端 XwxHbu | `app/services/asr_service.py`、`app/tools/asr_cli.py`、`app/api/asr.py` | 已完成 | `0c80583` fix(asr): 云端优先、本地 CLI 兜底；修正路径；`e827585` 修复本地 ASR 端口问题 |
| T-09 | 前端页面与对话交互 | 前端 qxqxqx1 | `frontend/index.html`、`frontend/app.js`、`frontend/style.css` | 已完成 | `c8b2d5d` feat: 更新前端页面及 ASR 接口 |
| T-10 | 前端语音录音与 ASR 对接 | 前端 qxqxqx1 | `frontend/app.js`（MediaRecorder、WAV 转换、/asr 对接） | 已完成 | `8532f60` 添加历史记录；`021b81e` 优化输入交互效果 |
| T-11 | 历史记录、导出 / 分享 / 删除 | 前端 qxqxqx1 | `frontend/app.js`（会话列表、导出、分享链接、导入、删除） | 已完成 | `6fbd349` 添加导出分享删除历史记录功能；`89a3706` 优化导出分享删除；`0324511` 优化导入导出功能 |
| T-12 | 云端 / 本地模型切换按钮 | 前端 qxqxqx1 | `frontend/app.js`（智能搜索开关）、`index.html` | 已完成 | `20a60a9` 添加云端与本地模型切换按钮；`0e9266a` 修复解析字段错误 |
| T-13 | 分支合并与协作 | 后端 XwxHbu / 前端 qxqxqx1 | `backend`、`frontend` → `main` | 已完成 | `8bb2ac6`、`b30233c`、`b8b70e5` 分支合并提交 |

## 2. 提交历史概览（按时间倒序）

- 仓库远程：GitHub 远程仓库；分支：`main`、`backend`、`frontend`；
- 提交总数：31（XwxHbu 18 条，qxqxqx1 13 条）；
- 提交信息风格：`feat(模块): 说明 [T-编号]`、`fix(模块): 说明`、`chore: 说明`，含 1 条 Revert 与多次分支合并；
- 工作树：仅 `.idea` 下 IDE 工程文件有未提交改动，源码无未提交修改。

## 3. 分工与贡献（按提交归属推断，待核实）

| 成员（Git 作者） | 承担方向 | 主要产出 |
| --- | --- | --- |
| XwxHbu | 后端 + 智能体 + 数据库 | 项目骨架、LLM 路由兜底、Function Calling 工具、智能体编排、数据模型与 CRUD、ASR / 视觉后端、配置与测试 |
| qxqxqx1 | 前端 + 语音 / 视觉对接 | 聊天界面、摄像头拍照、录音与 ASR 对接、历史记录与导出分享导入、模型切换开关、输入交互优化 |

## 4. 变更同步痕迹

- 同一功能在后端、前端分支分别提交后合并到主干（见 T-07、T-08、T-09、T-13 的合并提交）；
- 修复类提交与问题对应：视觉解析回退（`bb69fb2`）后再优化、云端失效修复（`f5f76e6`）、ASR 端口修复（`e827585`）、字段解析修复（`0e9266a`）；
