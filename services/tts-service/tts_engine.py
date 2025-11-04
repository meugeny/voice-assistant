# tts_engine.py — вариант через системный бинарь piper
import uuid
import pathlib
import subprocess

class TTSEngine:
    def __init__(self, model_path: str, out_dir: str = "out_audio", piper_bin: str = "piper"):
        self.model_path = model_path
        self.out_dir = pathlib.Path(out_dir)
        self.out_dir.mkdir(exist_ok=True, parents=True)
        self.piper_bin = piper_bin

    def speak_to_file(self, text: str) -> str:
        out_name = f"reply_{uuid.uuid4().hex}.wav"
        out_path = self.out_dir / out_name
        # Piper читает текст из stdin и пишет валидный WAV
        subprocess.run(
            [self.piper_bin, "--model", self.model_path, "--output_file", out_path.as_posix()],
            input=text.encode("utf-8"),
            check=True
        )
        return str(out_path)
