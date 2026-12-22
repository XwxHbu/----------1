"""FastAPI 入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from app.core.exceptions import http_exception_handler
from app.api import chat, records, vision
from app.db.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="助农问诊智能种植顾问", lifespan=lifespan)
app.add_exception_handler(HTTPException, http_exception_handler)

app.include_router(chat.router, tags=["chat"])
app.include_router(records.router, tags=["records"])
app.include_router(vision.router, tags=["vision"])