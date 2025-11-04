# services/asr-service/asr_engine.py
from faster_whisper import WhisperModel

class ASREngine:
    def __init__(self, model_path: str = "large-v3"):
        # model_path может быть именем модели, которую faster-whisper скачает,
        # или локальным путём к весам
        # device="cpu" сначала, чтобы не забирать VRAM у LLM
        self.model = WhisperModel(model_path, device="cpu", compute_type="int8")

    def transcribe_file(self, audio_path: str) -> str:
        segments, info = self.model.transcribe(
            audio_path,
            language="ru",
            beam_size=5,
        )
        text_chunks = []
        for seg in segments:
            text_chunks.append(seg.text)
        return " ".join(text_chunks).strip()
