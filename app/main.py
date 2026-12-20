"""FastAPI 入口"""
from fastapi import FastAPI, HTTPException
from app.core.exceptions import http_exception_handler
from app.api import chat, records, vision, asr

app = FastAPI(title="助农问诊智能种植顾问")
app.add_exception_handler(HTTPException, http_exception_handler)

# app.include_router(chat.router, tags=["chat"])
# app.include_router(records.router, tags=["records"])
# app.include_router(vision.router, tags=["vision"])
# app.include_router(asr.router, tags=["asr"])