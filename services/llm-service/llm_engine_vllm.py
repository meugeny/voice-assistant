from vllm import LLM, SamplingParams

class VLLMEngine:
    def __init__(
        self,
        model_name: str = "Qwen/Qwen2-7B-Instruct-AWQ",
        max_model_len: int = 2048,
    ):
        self.llm = LLM(
            model=model_name,
            dtype="auto",
            # было: quantization="awq"
            quantization="awq_marlin",
            max_model_len=max_model_len,
            gpu_memory_utilization=0.90,
            # было: swap_space=16
            swap_space=2,              # или 4; главное < вашей RAM
            enforce_eager=True,
            # опционально:
            disable_log_stats=True,
        )
        self.sampling = SamplingParams(
            temperature=0.7, max_tokens=256, stop=["User:", "System:"]
        )

    def build_prompt(self, system_prompt: str, history: list[dict], user_text: str) -> str:
        conv = [f"System: {system_prompt}"]
        for turn in history:
            role = "User" if turn["role"] == "user" else "Assistant"
            conv.append(f"{role}: {turn['text']}")
        conv.append(f"User: {user_text}")
        conv.append("Assistant:")
        return "\n".join(conv)

    def generate(self, system_prompt: str, history: list[dict], user_text: str) -> str:
        prompt = self.build_prompt(system_prompt, history, user_text)
        outs = self.llm.generate([prompt], self.sampling)
        return outs[0].outputs[0].text.strip()
