#!/bin/bash

USER="lqx"
HOST="jp01"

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
  /Users/de/dewww/dnexts/py-dnexts-elliott \
  "$USER@$HOST:/home/lqx/dev/dnexts" && \
echo "" && \
echo "✅ Files have been synced to $HOST server." && \
echo ""