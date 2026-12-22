"""POST /diagnose/image"""
"""POST /diagnose/image"""
from fastapi import APIRouter, Depends, UploadFile, File
from sqlmodel import Session
from app.dependencies import get_router
from app.services.vision_service import VisionService
from app.db.database import get_session
from app.services import db_service

router = APIRouter()


def _parse_fields(desc: str) -> dict:
    """按 '病害名称：/症状：/用药方案：' 解析，解析失败则兜底"""
    lines = [l.strip() for l in desc.splitlines() if l.strip()]
    disease = next((l.split("：", 1)[1].strip() for l in lines if l.startswith("病害名称")), "")
    symptoms = next((l.split("：", 1)[1].strip() for l in lines if l.startswith("症状")), "")
    treatment = next((l.split("：", 1)[1].strip() for l in lines if l.startswith("用药方案")), "")

    # 模型输出格式偏离时，至少保证有内容落库
    if not disease and not symptoms and not treatment:
        symptoms = desc[:500]
    return {"disease": disease, "symptoms": symptoms, "treatment": treatment}


@router.post("/diagnose/image")
async def diagnose_image(
    file: UploadFile = File(...),
    llm_router=Depends(get_router),
    session: Session = Depends(get_session),
):
    image_bytes = await file.read()
    service = VisionService(llm_router)
    result = await service.identify(image_bytes, file.content_type or "image/jpeg")

    desc = result["description"]
    fields = _parse_fields(desc)
    record = db_service.create_diagnosis(
        session,
        image_path=file.filename or "",
        crop="",
        **fields,
    )
    return {
        "record_id": record.id,
        "disease": record.disease,
        "symptoms": record.symptoms,
        "treatment": record.treatment,
        "description": desc,
    }