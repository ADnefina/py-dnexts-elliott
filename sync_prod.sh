#!/bin/bash

USER="lqx"
HOST="jp01"

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

rsync -avz --delete \
  --exclude '.yml' \
  --exclude '.coverage' \
  --exclude 'profile_results.prof' \
  --exclude '.git/' \
  --exclude '.venv/' \
  --exclude '.venvbak/' \
  --exclude '.vscode/' \
  --exclude '.ruff_cache/' \
  --exclude 'outputs/' \
  --exclude 'backup/' \
  --exclude 'logs/' \
  --exclude 'consoles/' \
  --exclude 'doc/' \
  --exclude '.coverage' \
  --exclude '.coverage.**' \
  --exclude '**/__pycache__/' \
  "$SCRIPT_DIR" \
  "$USER@$HOST:/home/lqx/dev/dnexts"

echo "" && \
echo "✅ Files in [$SCRIPT_DIR] have been synced to $HOST server." && \
echo ""