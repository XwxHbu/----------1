"""Qwen3-ASR 本地服务（OpenVINO）"""
import os
import tempfile
import librosa
import openvino_genai as ov_genai
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse

MODEL_DIR = r"D:\CHB\qwen3-asr-paloik"
CACHE_DIR = r"D:\CHB\ov_cache"
DEVICE = "CPU"  # 或 "NPU"

app = FastAPI(title="Qwen3-ASR 本地服务")

print("正在加载 ASR 流水线...")
pipe = ov_genai.ASRPipeline(MODEL_DIR, DEVICE, CACHE_DIR=CACHE_DIR)
print("流水线已就绪。")


@app.post("/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    language: str = Form("Chinese"),
    max_new_tokens: int = Form(512),
):
    suffix = os.path.splitext(file.filename or "audio.wav")[1] or ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        audio, _ = librosa.load(tmp_path, sr=16000, mono=True)
        config = pipe.get_generation_config()
        config.language = language
        config.max_new_tokens = max_new_tokens
        result = pipe.generate(audio.tolist(), config)
        return {"text": result.texts[0]}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})
    finally:
        os.unlink(tmp_path)


@app.get("/health")
async def health():
    return {"status": "ok"}