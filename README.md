### Запуск/остановка
./run_local.sh
./stop_local.sh

### Подключиться к уже запущенной
tmux attach -t va

# Voice Assistant (ASR → vLLM → TTS → Frontend)

Локальный голосовой чат-бот с микросервисной архитектурой.  
Пайплайн: **запись аудио → ASR (faster-whisper) → LLM (vLLM, Qwen2-7B-AWQ/Marlin) → TTS (Piper) → проигрывание ответа + GIF**.  
Оптимизирован под **GPU RTX 3060 12 GB** (LLM на GPU, ASR/TTS на CPU).

---

## Архитектура

```
voice-assistant/
├─ frontend/                  # index.html, style.css, script.js, talking.gif, talking-still.png
├─ services/
│  ├─ asr-service/            # FastAPI + faster-whisper (CPU int8)
│  │   ├─ app.py
│  │   └─ asr_engine.py
│  ├─ llm-service/            # FastAPI + vLLM (Qwen2-7B-Instruct-AWQ)
│  │   ├─ app.py
│  │   └─ llm_engine_vllm.py
│  ├─ tts-service/            # FastAPI + Piper (Python API)
│  │   ├─ app.py
│  │   └─ tts_engine.py
│  │   └─ models/ru/...onnx (+ .onnx.json)
│  └─ gateway/                # FastAPI: склейка сервисов + раздача фронта
│      ├─ app.py
│      └─ reply_audio/        # сюда сохраняются WAV-ответы
├─ .vscode/settings.json
├─ run_local.sh               # запуск всех сервисов
└─ stop_local.sh              # остановка всех сервисов
```

---

## Требования

- Ubuntu 22.04+ (желательно)
- Python 3.12 (под проект уже настроен venv)
- NVIDIA GPU (например, RTX 3060 12 GB) + драйвер + CUDA 12.1
- ffmpeg (для конверта аудио)
- zstd (для распаковки голосов Piper)

```bash
sudo apt-get update
sudo apt-get install -y ffmpeg zstd
```

---

## Установка

1) Клонируйте репозиторий и создайте окружение:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip -q install --upgrade pip
```

2) Установите зависимости сервисов (минимум для старта):
```bash
pip install fastapi uvicorn[standard] requests
pip install "torch>=2.3.0" --index-url https://download.pytorch.org/whl/cu121
pip install vllm transformers accelerate
pip install faster-whisper soundfile
pip install piper-tts
```

> Если `piper-tts` не ставится, можно использовать системный бинарь `piper` (см. раздел Траблшутинг).

---

## Модели

### ASR (faster-whisper)
По умолчанию в `services/asr-service/asr_engine.py` используется модель `large-v3` в **CPU int8**.  
Менять модель можно в конструкторе `ASREngine(model_path=...)`.

### LLM (vLLM)
Файл `services/llm-service/llm_engine_vllm.py` настроен на:
- `Qwen/Qwen2-7B-Instruct-AWQ`
- квантовка `awq_marlin`
- `max_model_len=2048`, `gpu_memory_utilization=0.90`, `swap_space=2`

Можно подменить модель на совместимую (AWQ/GPTQ) и подстроить параметры при OOM.

### TTS (Piper)

1. Скачайте голос для Piper (напр., из набора `rhasspy/piper-voices` на Hugging Face):
   - Нужны **два файла**: `...onnx` и соответствующий `...onnx.json`.
2. Разместите их, например, так:
```
services/tts-service/models/ru/ru_RU-<voice>.onnx
services/tts-service/models/ru/ru_RU-<voice>.onnx.json
```
3. Укажите путь сервису через переменную окружения или константу:
```bash
export PIPER_MODEL_PATH="services/tts-service/models/ru/ru_RU-<voice>.onnx"
```

---

## Запуск

### Вариант A: одной командой (без tmux)

Скрипт поднимает 4 сервиса в фоне, пишет логи и PID-файлы.

```bash
chmod +x run_local.sh stop_local.sh
./run_local.sh
# позже:
./stop_local.sh
```

Проверь:
- Gateway API: http://localhost:8000/docs  
- UI: http://localhost:8000/

### Вариант B: через tmux (если установлен)
```bash
sudo apt-get install -y tmux
./run_local.sh       # скрипт создаёт сессию 'va'
# остановить: tmux kill-session -t va
```

---

## Фронтенд

- Открыть: `http://localhost:8000/`
- Кнопка **«Запись»** — старт/стоп записи (MediaRecorder).
- После отправки аудио на `/v1/talk` UI показывает распознанный текст, ответ бота и проигрывает TTS WAV.
- GIF «спит» стоп-кадром и оживает **только во время воспроизведения звука** (или при ручном Play).

Файлы:
- `frontend/index.html`
- `frontend/style.css`
- `frontend/script.js`
- `frontend/talking.gif` + `frontend/talking-still.png`

Gateway монтирует статику на `/static` и отдаёт `/` → `index.html`.

---

## Конфигурация

Через переменные окружения (по желанию):

```bash
export ASR_URL="http://localhost:8001/v1/asr/transcribe"
export LLM_URL="http://localhost:8002/v1/llm/generate"
export TTS_URL="http://localhost:8003/v1/tts/speak"
export PIPER_MODEL_PATH="services/tts-service/models/ru/ru_RU-<voice>.onnx"
```

(В `services/gateway/app.py` эти переменные читаются через `os.getenv(...)`.)

---

## REST API эндпоинты

### Gateway
- `GET /` — фронтенд (index.html)
- `GET /static/*` — статика
- `GET /healthz` — healthcheck
- `POST /v1/talk` — форма с `audio_file` (WAV/WebM)  
  **Ответ:**
  ```json
  {
    "user_text": "<распознанный текст>",
    "bot_text": "<ответ LLM>",
    "audio_url": "/v1/audio/reply_xxx.wav"
  }
  ```
- `GET /v1/audio/{fname}` — выдача сгенерированного WAV

### ASR (`services/asr-service`)
- `POST /v1/asr/transcribe` — принимает `audio_file` (multipart/form-data)  
  **Ответ:** `{"text": "..."}`

### LLM (`services/llm-service`)
- `POST /v1/llm/generate`  
  **Тело:**
  ```json
  {
    "system_prompt": "строка",
    "history": [{"role":"user|assistant", "text":"..."}],
    "user_text": "..."
  }
  ```
  **Ответ:** `{"answer_text": "..."}`

### TTS (`services/tts-service`)
- `POST /v1/tts/speak` — принимает `{"text":"..."}`  
  **Ответ:** бинарный `audio/wav` (FileResponse)
- `GET /v1/tts/audio/{fname}` — (опционально) раздача ранее сгенерированных WAV

---

## Тест end-to-end

```bash
# подготовьте WAV 16k/mono
ffmpeg -y -i sample.mp3 -ac 1 -ar 16000 sample.wav

# вызов пайплайна
curl -s -X POST "http://localhost:8000/v1/talk"   -F "audio_file=@sample.wav;type=audio/wav" | jq .

# скачайте ответ
curl -s "http://localhost:8000/v1/audio/reply_XXXX.wav" -o reply.wav
ffplay -autoexit reply.wav
```

---

## Мобильный доступ + HTTPS

Откройте UI с телефона в той же сети:
- Узнайте IP ПК: `hostname -I | awk '{print $1}'`
- Откройте: `http://<IP>:8000/`

> Запись микрофона по IP обычно требует **HTTPS** (правило браузеров).  
> На **localhost** запись работает без HTTPS.  
> Для теста по IP можно поднять самоподписанный сертификат:
> ```bash
> sudo apt-get install -y mkcert
> mkcert -install
> mkcert localhost 192.168.1.42
> uvicorn app:app --host 0.0.0.0 --port 8000 >   --ssl-keyfile ./localhost+1-key.pem >   --ssl-certfile ./localhost+1.pem
> ```
> Затем открыть `https://<IP>:8000/` и разрешить микрофон.

---

## Траблшутинг

- **ASGI “Could not import module app”**  
  Запускайте `uvicorn` из папки сервиса; убедитесь, что файл называется `app.py` и переменная `app = FastAPI(...)` существует.

- **ASR 422/415**  
  Убедитесь, что поле формы называется `audio_file`, формат WAV/WebM и частота 16 kHz/моно (для лучшего распознавания).

- **vLLM OOM / “too large swap space”**  
  Уменьшите `max_model_len` (1536/1024), `max_tokens` (200), `swap_space` (2–4), закройте лишние процессы (`nvidia-smi`).  
  Модель: `Qwen/Qwen2-7B-Instruct-AWQ` с `quantization="awq_marlin"` — самое бережное для 12 GB.

- **TTS (Piper) 500 / несовместимые чанки**  
  Проверьте, что рядом с `.onnx` лежит соответствующий `.onnx.json`.  
  В проекте реализована запись WAV «потоково», поддерживающая разные версии piper-tts.  
  При желании можно заменить на вызов системного бинаря `piper` через `subprocess`.

- **Фронтенд 404 для css/js/gif**  
  Пути должны быть вида `/static/style.css`, `/static/script.js`, `/static/talking.gif`.  
  Жёсткое обновление страницы: **Ctrl+F5**.

- **Скрипт stop_local.sh ничего не останавливает**  
  Используйте расширенный `stop_local.sh` (убивает tmux-сессию `va`, процессы по PID-файлам и слушателей портов 8000–8003).  
  Также можно:  
  ```bash
  pkill -f "uvicorn app:app"
  sudo lsof -i :8000-8003 -t | xargs -r kill
  ```

---

## План доработок

- [ ] Стриминг токенов от vLLM (SSE) и частичная TTS-озвучка.
- [ ] Смена голосов Piper на лету (параметр в API).
- [ ] Веб-сокеты для статусов и индикации прогресса.
- [ ] Docker/Docker-Compose с профилями GPU/CPU.
- [ ] Логи/метрики: Prometheus + Grafana.
- [ ] Журнал диалогов и воспроизведение истории.

---

## Лицензии моделей

- **Qwen/Qwen2-7B-Instruct-AWQ** — см. лицензию в карточке модели на Hugging Face.
- **faster-whisper** — лицензия MIT.
- **Piper TTS** — лицензия MIT; **голоса** могут иметь собственные лицензии (часто CC-BY/CC-BY-SA) — проверяйте архивы голоса (`LICENSE`).
