#!/bin/bash

USER="dnext"
HOST="next"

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
  --exclude 'outputs/' \
  --exclude 'backup/' \
  --exclude 'logs/' \
  --exclude 'consoles/' \
  --exclude 'doc/' \
  --exclude '**/__pycache__/' \
  "$SCRIPT_DIR" \
  "$USER@$HOST:/Users/dnext/dev"

echo ""
echo "✅ Files have been synced to the '$HOST' server."
echo ""