#!/usr/bin/env python3
"""一键生成 agri-doctor 项目结构（A/B 分工）"""
from pathlib import Path

ROOT = Path("agri-doctor")

# 文件 -> 初始内容（占位）
FILES = {
    # ---------- A：后端 + 智能体 ----------
    "app/__init__.py": "",
    "app/main.py": '"""FastAPI 入口"""\nfrom fastapi import FastAPI\n\napp = FastAPI(title="助农问诊智能种植顾问")\n',
    "app/config.py": '"""pydantic-settings 配置"""\n',
    "app/dependencies.py": '"""依赖注入"""\n',
    "app/core/__init__.py": "",
    "app/core/router.py": '"""LLMRouter：云端优先 + 本地兜底"""\n',
    "app/core/exceptions.py": '"""统一异常处理"""\n',
    "app/models/__init__.py": "",
    "app/models/diagnosis.py": '"""DiagnosisRecord 表"""\n',
    "app/models/message.py": '"""ChatMessage 表"""\n',
    "app/schemas/__init__.py": "",
    "app/schemas/chat.py": '"""Chat 请求/响应模型"""\n',
    "app/schemas/record.py": '"""问诊记录响应模型"""\n',
    "app/services/__init__.py": "",
    "app/services/agent_service.py": '"""Function Calling 编排"""\n',
    "app/services/db_service.py": '"""问诊记录 CRUD"""\n',
    "app/tools/__init__.py": '"""工具注册表"""\n',
    "app/tools/pesticide_price.py": '"""查农资价格工具"""\n',
    "app/tools/weather.py": '"""查天气工具"""\n',
    "app/api/__init__.py": "",
    "app/api/chat.py": '"""POST /chat"""\n',
    "app/api/records.py": '"""GET /records"""\n',
    "app/db/__init__.py": "",
    "app/db/database.py": '"""SQLModel engine + session"""\n',
    "app/db/init_db.py": '"""建表"""\n',
    "tests/__init__.py": "",
    "tests/test_router.py": '"""降级逻辑单测"""\n',

    # ---------- B：前端 + 语音/视觉 ----------
    "app/services/vision_service.py": '"""叶片病害识别"""\n',
    "app/services/asr_service.py": '"""方言语音识别"""\n',
    "app/services/tts_service.py": '"""TTS 后端备选"""\n',
    "app/schemas/vision.py": '"""图片上传响应模型"""\n',
    "app/schemas/asr.py": '"""语音识别响应模型"""\n',
    "app/api/vision.py": '"""POST /diagnose/image"""\n',
    "app/api/asr.py": '"""POST /asr"""\n',
    "frontend/index.html": '<!DOCTYPE html>\n<html lang="zh-CN">\n<head><meta charset="UTF-8"><title>助农问诊</title></head>\n<body>\n  <h1>助农问诊智能种植顾问</h1>\n  <script src="app.js"></script>\n</body>\n</html>\n',
    "frontend/app.js": '// 前端逻辑：上传、录音、TTS 播放\n',
    "frontend/style.css": '/* 样式 */\n',
    "docker-compose.yml": 'services:\n  ollama:\n    image: ollama/ollama\n    ports:\n      - "11434:11434"\n',

    # ---------- 共享 ----------
    "docs/01-specification.md": "# 规格说明书\n\n## 用户故事\n\n### US-01 拍照问诊\n- Given ...\n- When ...\n- Then ...\n",
    "docs/02-technical-design.md": "# 技术设计文档\n\n## 架构图\n\n## 接口定义\n\n## 数据模型\n\n## 降级策略\n",
    "docs/03-task-list.md": "# 任务清单\n\n| 任务ID | 负责人 | 描述 | 状态 | 关联提交 |\n|---|---|---|---|---|\n| T-01 | A | 项目骨架 | 待办 | |\n",
    ".env.example": (
        "# 云端（优先）\n"
        "CLOUD_BASE_URL=https://your-cloud-endpoint/v1\n"
        "CLOUD_API_KEY=sk-xxx\n"
        "CLOUD_MODEL=qwen-vl-plus\n"
        "CLOUD_TIMEOUT=15\n\n"
        "# 本地兜底\n"
        "LOCAL_BASE_URL=http://localhost:11434/v1\n"
        "LOCAL_MODEL=qwen2.5:7b\n"
        "LOCAL_VISION_MODEL=qwen2.5vl:3b\n"
        "LOCAL_TIMEOUT=60\n\n"
        "# 路由策略\n"
        "COOLDOWN_SECONDS=30\n\n"
        "# 数据库\n"
        "DATABASE_URL=sqlite:///./agri_doctor.db\n\n"
        "# 本地 ASR\n"
        "QWEN3_ASR_MODEL_ID=Qwen/Qwen3-ASR-0.6B\n"
    ),
    "requirements.txt": (
        "fastapi\n"
        "uvicorn[standard]\n"
        "httpx\n"
        "sqlmodel\n"
        "python-multipart\n"
        "pydantic-settings\n"
        "python-dotenv\n"
        "qwen-asr\n"
        "pytest\n"
    ),
    ".gitignore": (
        ".env\n"
        "*.db\n"
        "__pycache__/\n"
        "*.pyc\n"
        "models/\n"
        ".venv/\n"
        "venv/\n"
        ".idea/\n"
        ".vscode/\n"
        "*.log\n"
    ),
    "README.md": "# 助农问诊智能种植顾问\n\n## 运行\n\n```bash\npip install -r requirements.txt\nuvicorn app.main:app --reload\n```\n",
}


def main():
    for rel_path, content in FILES.items():
        path = ROOT / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            print(f"[skip] {path}")
            continue
        path.write_text(content, encoding="utf-8")
        print(f"[create] {path}")

    # 空目录（无文件但需要存在）
    for d in ["frontend/assets", "scripts"]:
        (ROOT / d).mkdir(parents=True, exist_ok=True)
        print(f"[dir] {ROOT / d}")

    print(f"\n完成，共 {len(FILES)} 个文件。根目录：{ROOT.resolve()}")


if __name__ == "__main__":
    main()