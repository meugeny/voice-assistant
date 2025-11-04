from llm_engine_vllm import VLLMEngine

if __name__ == "__main__":
    eng = VLLMEngine("Qwen/Qwen2-7B-Instruct-AWQ", max_model_len=2048)
    ans = eng.generate(
        "Ты дружелюбный ассистент, отвечаешь по-русски кратко.",
        [],
        "Привет! Кто ты?"
    )
    print("LLM(vLLM):", ans)
