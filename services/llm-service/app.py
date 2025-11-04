from fastapi import FastAPI
from pydantic import BaseModel
from llm_engine_vllm import VLLMEngine

class GenRequest(BaseModel):
    system_prompt: str
    history: list[dict] = []
    user_text: str

class GenResponse(BaseModel):
    answer_text: str

app = FastAPI(title="LLM Service (vLLM)", version="v1")

# Инициализируем один раз
engine = VLLMEngine(model_name="Qwen/Qwen2-7B-Instruct-AWQ", max_model_len=2048)

@app.post("/v1/llm/generate", response_model=GenResponse)
def generate(req: GenRequest):
    text = engine.generate(req.system_prompt, req.history, req.user_text)
    return GenResponse(answer_text=text)
