"""FastAPI 入口：运行本文件即可同时启动主服务和本地 ASR 服务"""
import socket
import threading
import time
import uvicorn
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.exceptions import http_exception_handler
from app.api import chat, records, vision, asr
from app.db.database import init_db
from app.models.diagnosis import DiagnosisRecord  # noqa: F401
from app.models.message import ChatMessage        # noqa: F401
from app.models.conversation import Conversation  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="助农问诊智能种植顾问", lifespan=lifespan)
app.add_exception_handler(HTTPException, http_exception_handler)

app.include_router(chat.router, tags=["chat"])
app.include_router(records.router, tags=["records"])
app.include_router(vision.router, tags=["vision"])
app.include_router(asr.router, tags=["asr"])

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    def index():
        return FileResponse(FRONTEND_DIR / "index.html")


def wait_port(port: int, timeout: int = 60) -> bool:
    start = time.time()
    while time.time() - start < timeout:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(1)
    return False


def start_asr_background():
    """后台线程启动本地 ASR 服务（app.tools.asr_cli:app，端口 7861）"""
    import importlib.util

    if importlib.util.find_spec("app.tools.asr_cli") is None:
        print("[ASR] 未找到 app.tools.asr_cli，/asr 接口将不可用")
        return

    def run():
        try:
            uvicorn.run(
                "app.tools.asr_cli:app",
                host="127.0.0.1",
                port=7861,
                log_level="warning",
            )
        except Exception as e:
            print(f"[ASR] 后台 ASR 服务启动失败: {e}")

    t = threading.Thread(target=run, daemon=True)
    t.start()

    if wait_port(7861):
        print("[ASR] 本地 ASR 服务已就绪")
    else:
        print("[ASR] 本地 ASR 服务启动超时，/asr 将不可用")


if __name__ == "__main__":
    start_asr_background()
    print("主服务: http://127.0.0.1:8003")
    print("接口文档: http://127.0.0.1:8003/docs")
    print("前端页面: http://127.0.0.1:8003/")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8003, reload=False)