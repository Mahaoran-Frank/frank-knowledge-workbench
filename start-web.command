#!/bin/zsh

set -e
cd "${0:A:h}"

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi

.venv/bin/python -m pip install -r requirements.txt

if [[ ! -d frontend/node_modules ]]; then
  npm --prefix frontend install
fi

cleanup() {
  if [[ -n "$API_PID" ]]; then
    kill "$API_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

PYTHONDONTWRITEBYTECODE=1 .venv/bin/uvicorn api:app --host 127.0.0.1 --port 8000 &
API_PID=$!

echo "Frank Knowledge System 已启动："
echo "前端：http://localhost:3000"
echo "后端：http://localhost:8000/docs"

npm --prefix frontend run dev
