#!/usr/bin/env bash
set -euo pipefail

echo "[stop] stopping services..."

# 1) если есть tmux-сессия va — убить
if command -v tmux >/dev/null 2>&1; then
  if tmux has-session -t va 2>/dev/null; then
    echo "[stop] tmux session 'va' found -> killing"
    tmux kill-session -t va || true
  else
    echo "[stop] no tmux session 'va'"
  fi
fi

# 2) если есть PID-файлы — убить по ним
if [ -d logs ]; then
  for n in asr llm tts gateway; do
    if [ -f "logs/${n}.pid" ]; then
      pid=$(cat "logs/${n}.pid" || true)
      if [ -n "${pid}" ] && kill -0 "${pid}" 2>/dev/null; then
        echo "[stop] killing ${n} pid=${pid}"
        kill "${pid}" 2>/dev/null || true
      fi
      rm -f "logs/${n}.pid"
    fi
  done
else
  echo "[stop] no logs/ dir with pid files"
fi

sleep 0.5

# 3) добить по портам (слушающие)
for p in 8000 8001 8002 8003; do
  pids=$(sudo lsof -i :$p -sTCP:LISTEN -t 2>/dev/null || true)
  if [ -n "${pids}" ]; then
    echo "[stop] killing port $p -> ${pids}"
    echo "${pids}" | xargs -r kill
  fi
done

sleep 0.5

# 4) финальный удар по uvicorn, если вдруг осталось
pkill -f "uvicorn app:app --host 0.0.0.0 --port" 2>/dev/null || true

echo "[stop] done."
