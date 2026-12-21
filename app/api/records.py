"""GET/POST/DELETE /records"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session
from app.db.database import get_session
from app.services import db_service
from app.models.diagnosis import DiagnosisRecord

router = APIRouter()


class DiagnosisCreate(BaseModel):
    disease: str = ""
    crop: str = ""
    symptoms: str = ""
    treatment: str = ""
    image_path: str | None = None


@router.get("/records")
def list_records(session: Session = Depends(get_session)):
    return db_service.list_diagnoses(session)


@router.post("/records")
def create_record(body: DiagnosisCreate, session: Session = Depends(get_session)):
    return db_service.create_diagnosis(session, **body.model_dump())


@router.get("/records/{record_id}")
def get_record(record_id: int, session: Session = Depends(get_session)):
    record = db_service.get_diagnosis(session, record_id)
    if not record:
        raise HTTPException(404, "记录不存在")
    return record


@router.delete("/records/{record_id}")
def delete_record(record_id: int, session: Session = Depends(get_session)):
    if not db_service.delete_diagnosis(session, record_id):
        raise HTTPException(404, "记录不存在")
    return {"deleted": True}