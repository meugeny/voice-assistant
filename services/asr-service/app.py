# services/asr-service/app.py
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse
from asr_engine import ASREngine

app = FastAPI(title="ASR Service", version="v1")
engine = ASREngine()  # по умолчанию device="cpu", int8 — экономно

@app.post("/v1/asr/transcribe")
async def transcribe(audio_file: UploadFile = File(...)):
    data = await audio_file.read()
    tmp_path = "temp_input.wav"
    with open(tmp_path, "wb") as f:
        f.write(data)
    text = engine.transcribe_file(tmp_path)
    return JSONResponse({"text": text})
