#!/bin/zsh

set -e
cd "${0:A:h}"

if [[ ! -x ".venv/bin/streamlit" ]]; then
  echo "项目依赖尚未安装，请先运行 README 中的安装命令。"
  read -k 1 "?press any key to close"
  exit 1
fi

open "http://localhost:8501"
exec .venv/bin/streamlit run app.py --server.headless true --server.port 8501
