# services/gateway/app.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import os
import uuid
import requests

# ==== Конфиг через переменные окружения (можно переопределить при запуске) ====
ASR_URL = os.getenv("ASR_URL", "http://localhost:8001/v1/asr/transcribe")
LLM_URL = os.getenv("LLM_URL", "http://localhost:8002/v1/llm/generate")
TTS_URL = os.getenv("TTS_URL", "http://localhost:8003/v1/tts/speak")

# ==== Инициализация приложения ====
app = FastAPI(title="Gateway", version="v1")

# Где лежит фронтенд (index.html, script.js, style.css, talking.gif)
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend"))
if not os.path.isdir(FRONTEND_DIR):
    raise RuntimeError(f"Frontend directory not found: {FRONTEND_DIR}")

# Раздаём статику на /static/*
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

# Главная страница (отдаём index.html)
@app.get("/")
def root():
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if not os.path.isfile(index_path):
        raise HTTPException(status_code=404, detail="index.html not found")
    return FileResponse(index_path)

# Папка для готовых ответов озвучки
OUT_DIR = os.path.join(os.path.dirname(__file__), "reply_audio")
os.makedirs(OUT_DIR, exist_ok=True)

# Простой healthcheck
@app.get("/healthz")
def healthz():
    return {"status": "ok"}

# ==== Склейка пайплайна: аудио -> ASR -> LLM -> TTS ====
@app.post("/v1/talk")
async def talk(audio_file: UploadFile = File(...)):
    try:
        # 1) аудио -> ASR
        audio_bytes = await audio_file.read()
        asr_resp = requests.post(
            ASR_URL,
            files={"audio_file": ("user.wav", audio_bytes, audio_file.content_type or "audio/wav")},
            timeout=120,
        )
        if not asr_resp.ok:
            raise HTTPException(status_code=502, detail=f"ASR error: {asr_resp.status_code} {asr_resp.text}")
        user_text = asr_resp.json().get("text", "").strip()

        # 2) текст -> LLM
        llm_payload = {
            "system_prompt": "Ты дружелюбный ассистент и отвечаешь по-русски кратко.",
            "history": [],
            "user_text": user_text,
        }
        llm_resp = requests.post(LLM_URL, json=llm_payload, timeout=240)
        if not llm_resp.ok:
            raise HTTPException(status_code=502, detail=f"LLM error: {llm_resp.status_code} {llm_resp.text}")
        bot_text = llm_resp.json().get("answer_text", "").strip()

        # 3) ответ -> TTS (получаем WAV-байты в теле)
        tts_resp = requests.post(TTS_URL, json={"text": bot_text}, timeout=240)
        if not tts_resp.ok:
            raise HTTPException(status_code=502, detail=f"TTS error: {tts_resp.status_code} {tts_resp.text}")
        wav_bytes = tts_resp.content

        # Сохраняем WAV локально и отдаём ссылку
        out_name = f"reply_{uuid.uuid4().hex}.wav"
        out_path = os.path.join(OUT_DIR, out_name)
        with open(out_path, "wb") as f:
            f.write(wav_bytes)

        return JSONResponse(
            {
                "user_text": user_text,
                "bot_text": bot_text,
                "audio_url": f"/v1/audio/{out_name}",
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gateway error: {e}")

# Раздача сгенерированного WAV
@app.get("/v1/audio/{fname}")
def get_audio(fname: str):
    path = os.path.join(OUT_DIR, fname)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="audio not found")
    return FileResponse(path, media_type="audio/wav", filename=fname)
