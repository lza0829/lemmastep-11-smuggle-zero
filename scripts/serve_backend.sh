#!/usr/bin/env bash
# -*- coding: utf-8 -*-
# 本机直接启动证阶后端（无 docker 时的等价路径）。
# 中文环境变量名通过 env 注入，避免不同 locale 下 bash 赋值解析问题；
# 容器/评测标准路径仍是 docker-compose.yml（Docker 直接注入中文 ENV）。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/backend"

PYTHON_BIN="${PYTHON:-python3}"
PORT="${PORT:-13010}"
HOST="${HOST:-127.0.0.1}"
# 用普通英文名接收覆盖值，再经 env 以中文键注入进程环境（shell 不解析中文变量名）
LIMIT_MS="${CHECK_LIMIT_MS:-8000}"

exec env \
  "证明目录=$ROOT/proofs" \
  "收口耗时上限毫秒=$LIMIT_MS" \
  "$PYTHON_BIN" -m uvicorn app.main:app --host "$HOST" --port "$PORT"
