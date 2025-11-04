#!/usr/bin/env bash
set -e
tmux new-session -d -s va "cd services/asr-service && uvicorn app:app --port 8001 --host 0.0.0.0"
tmux split-window -t va "cd services/llm-service && uvicorn app:app --port 8002 --host 0.0.0.0"
tmux split-window -t va "cd services/tts-service && uvicorn app:app --port 8003 --host 0.0.0.0"
tmux split-window -t va "cd services/gateway && uvicorn app:app --port 8000 --host 0.0.0.0"
tmux select-layout -t va tiled
tmux attach -t va
