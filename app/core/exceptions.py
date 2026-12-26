"""统一异常处理：把 HTTPException 转成 JSON 响应"""
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi import HTTPException


async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )