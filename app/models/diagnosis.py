"""DiagnosisRecord 表"""
from datetime import datetime, timezone
from sqlmodel import SQLModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DiagnosisRecord(SQLModel, table=True):
    __tablename__ = "diagnosisrecord"
    __table_args__ = {"extend_existing": True}

    id: int | None = Field(default=None, primary_key=True)
    image_path: str | None = Field(default=None, description="图片路径")
    disease: str = Field(default="", description="病害名称")
    crop: str = Field(default="", description="作物")
    symptoms: str = Field(default="", description="症状描述")
    treatment: str = Field(default="", description="用药/护理方案")
    created_at: datetime = Field(default_factory=utc_now)