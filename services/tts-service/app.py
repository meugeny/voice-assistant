from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from tts_engine import TTSEngine
import os

# укажи путь к твоему .onnx
PIPER_MODEL_PATH = os.environ.get(
    "PIPER_MODEL_PATH",
    "models/ru/voice.onnx"   # поменяй на своё имя файла
)

app = FastAPI(title="TTS Service (Piper)", version="v1")
engine: TTSEngine | None = None

class SpeakRequest(BaseModel):
    text: str

@app.on_event("startup")
def _startup():
    global engine
    engine = TTSEngine(model_path=PIPER_MODEL_PATH, out_dir="out_audio")

@app.post("/v1/tts/speak", response_class=FileResponse)
def speak(req: SpeakRequest):
    """Принимаем текст, возвращаем WAV (audio/wav)"""
    wav_path = engine.speak_to_file(req.text)
    return FileResponse(wav_path, media_type="audio/wav", filename=os.path.basename(wav_path))

# опционально: раздача ранее синтезированных файлов
@app.get("/v1/tts/audio/{fname}", response_class=FileResponse)
def get_audio(fname: str):
    path = os.path.join("out_audio", fname)
    return FileResponse(path, media_type="audio/wav", filename=fname)
