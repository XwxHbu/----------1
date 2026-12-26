"""FastAPI 入口：在 IDE 中直接点击运行本文件即可启动主服务 + 本地 ASR"""
import os
import socket
import sys
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

# 确保项目根目录在 sys.path 中，IDE 直接运行 app/main.py 时也能导入 app 包
BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.exceptions import http_exception_handler
from app.api import chat, records, vision, asr
from app.db.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="助农问诊智能种植顾问", lifespan=lifespan)
app.add_exception_handler(HTTPException, http_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, tags=["chat"])
app.include_router(records.router, tags=["records"])
app.include_router(vision.router, tags=["vision"])
app.include_router(asr.router, tags=["asr"])

FRONTEND_DIR = BASE_DIR / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    def index():
        return FileResponse(FRONTEND_DIR / "index.html")


def wait_port(port: int, timeout: int = 90) -> bool:
    start = time.time()
    while time.time() - start < timeout:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(1)
    return False


def start_asr_background():
    """后台线程启动本地 ASR 服务（app.tools.asr_cli:app，端口 7861）"""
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

    if wait_port(7861, timeout=90):
        print("[ASR] 本地 ASR 服务已就绪")
    else:
        print("[ASR] 本地 ASR 服务启动超时，/asr 将不可用")


def main():
    # 清理可能残留的环境变量覆盖
    os.environ.pop("LOCAL_ASR_BASE", None)

    start_asr_background()

    print("主服务: http://127.0.0.1:8003")
    print("接口文档: http://127.0.0.1:8003/docs")
    print("前端页面: http://127.0.0.1:8003/")

    # 使用 app 对象启动，避免 IDE 直接运行时模块导入路径问题
    uvicorn.run(app, host="127.0.0.1", port=8003, reload=False)


if __name__ == "__main__":
    main()
