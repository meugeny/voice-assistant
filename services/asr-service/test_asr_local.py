from asr_engine import ASREngine

if __name__ == "__main__":
    engine = ASREngine()
    text = engine.transcribe_file("sample_user.wav")  # положи тестовый wav рядом
    print("ASR:", text)