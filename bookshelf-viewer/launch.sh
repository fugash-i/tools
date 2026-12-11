#!/bin/bash
PORT=8901
PYTHON=/opt/anaconda3/envs/bookshelf-viewer/bin/python3
APPDIR="$(cd "$(dirname "$0")" && pwd)"
LOG=/tmp/vault-dashboard.log

if ! lsof -i "tcp:${PORT}" -sTCP:LISTEN >/dev/null 2>&1; then
  cd "$APPDIR"
  nohup "$PYTHON" main.py > "$LOG" 2>&1 &
  for _ in $(seq 1 20); do
    lsof -i "tcp:${PORT}" -sTCP:LISTEN >/dev/null 2>&1 && break
    sleep 0.5
  done
fi

open "http://localhost:${PORT}"
