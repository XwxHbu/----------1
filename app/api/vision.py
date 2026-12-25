"""POST /diagnose/image"""
from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlmodel import Session
import re

from app.dependencies import get_router
from app.services.vision_service import VisionService
from app.db.database import get_session
from app.services import db_service

router = APIRouter()

NOISE_PATTERNS = [
    r"^\s*\d+[\.、]\s*(分析|判断|描述|制定|格式化|总结|输出|用户要求)",
    r"^\s*(格式化输出|用户要求|最终输出|输出格式|总结)\s*[:：]?",
]


def _clean(v: str) -> str:
    v = (v or "").strip()
    v = re.sub(r"[*#>`]+", "", v)
    v = re.sub(r"^[<>＜＞\-\s]+", "", v)
    v = re.sub(r"[<>＜＞\s]+$", "", v)
    v = re.sub(r"\\n", "\n", v)
    return v.strip()


def _parse_fields(desc: str) -> dict:
    text = (desc or "").replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\\n", "\n")
    text = re.sub(r"[*#>`]+", "", text)

    labels = {
        "disease": ["病害名称", "病害", "病名", "诊断结果", "识别结果"],
        "symptoms": ["症状", "主要症状", "病症", "症状描述"],
        "treatment": ["用药方案", "方案", "防治方案", "治疗建议", "用药建议", "常用药剂", "药剂"],
    }
    all_labels = []
    for arr in labels.values():
        all_labels.extend(arr)

    def extract(keys):
        for key in keys:
            pattern = rf"{re.escape(key)}\s*[:：]\s*(.*?)(?=(?:{'|'.join(map(re.escape, all_labels))})\s*[:：]|$)"
            m = re.search(pattern, text, re.S)
            if m:
                val = _clean(m.group(1))
                # 过滤掉思考过程段落
                val_lines = []
                for line in val.splitlines():
                    if any(re.search(p, line) for p in NOISE_PATTERNS):
                        continue
                    val_lines.append(line)
                val = "\n".join(val_lines).strip()
                if val:
                    return val
        return ""

    disease = extract(labels["disease"])
    symptoms = extract(labels["symptoms"])
    treatment = extract(labels["treatment"])

    # 从 reasoning 的“格式化输出/最终输出/结论”段落里再提取一次
    if not disease and not symptoms and not treatment:
        m = re.search(r"(?:格式化输出|最终输出|输出格式|结论)[:：]?\s*(.+)$", text, re.S | re.I)
        if m:
            sub = m.group(1)
            dm = re.search(r"病害名称\s*[:：]\s*(.+)", sub)
            sm = re.search(r"症状\s*[:：]\s*(.+)", sub)
            tm = re.search(r"(?:用药方案|方案|常用药剂)\s*[:：]\s*(.+)", sub)
            if dm:
                disease = _clean(dm.group(1).splitlines()[0])
            if sm:
                symptoms = _clean(sm.group(1).splitlines()[0])
            if tm:
                treatment = _clean(tm.group(1).splitlines()[0])

    # 仍为空时，过滤思考编号行后取第一行
    if not disease and not symptoms and not treatment:
        lines = []
        for l in text.splitlines():
            l = l.strip()
            if not l:
                continue
            if any(re.search(p, l) for p in NOISE_PATTERNS):
                continue
            lines.append(l)
        if lines:
            disease = _clean(lines[0])[:80]
            symptoms = _clean("\n".join(lines[1:]))[:300]

    if not treatment and disease:
        treatment = "建议咨询当地农技人员，结合作物和病情选择登记药剂，按标签剂量喷施并注意安全间隔期。"

    return {"disease": disease, "symptoms": symptoms, "treatment": treatment}


@router.post("/diagnose/image")
async def diagnose_image(
    file: UploadFile = File(...),
    use_cloud: bool = Form(True),
    llm_router=Depends(get_router),
    session: Session = Depends(get_session),
):
    image_bytes = await file.read()
    service = VisionService(llm_router)
    result = await service.identify(
        image_bytes, file.content_type or "image/webp", use_cloud=use_cloud
    )

    desc = result.get("description", "")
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
        "description": desc or "模型未返回内容",
    }