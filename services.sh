#!/bin/bash

SERVICE_INPUT="$1"
ACTION="$2"

LOG_DIR="logs"
PID_DIR="pids"

DATE=$(date +%F)
LOG_FILE="$LOG_DIR/run-$DATE.log"

mkdir -p "$LOG_DIR"
mkdir -p "$PID_DIR"

if [ -z "$SERVICE_INPUT" ] || [ -z "$ACTION" ]; then
  echo "Usage: $0 {analyzer|ana|trade|tr} {start|stop|restart|status}"
  exit 1
fi

case "$SERVICE_INPUT" in
  analyzer|ana)
    SERVICE_NAME="analyzer"
    START_CMD='python -u src/main_analyzer.py'
    ;;
  trade|tr)
    SERVICE_NAME="trade"
    START_CMD='python -u src/main_trade.py'
    ;;
  *)
    echo "❌ Invalid service: $SERVICE_INPUT"
    echo "Usage: $0 {analyzer|ana|trade|tr} {start|stop|restart|status}"
    exit 1
    ;;
esac

PID_FILE="$PID_DIR/${SERVICE_NAME}.pid"

get_pid() {
  [ -f "$PID_FILE" ] && cat "$PID_FILE"
}

get_pgid() {
  PID=$(get_pid)
  [ -n "$PID" ] || return 1
  ps -o pgid= -p "$PID" 2>/dev/null | tr -d ' '
}

is_running() {
  [ -f "$PID_FILE" ] || return 1

  PID=$(cat "$PID_FILE")
  [ -n "$PID" ] || return 1

  ps -p "$PID" > /dev/null 2>&1
}

start() {
  if is_running; then
    echo "⚠️ $SERVICE_NAME already running (PID=$(get_pid))"
    return 0
  fi

  echo "🚀 Starting $SERVICE_NAME ..."
  echo "📝 Log file: $LOG_FILE"
  echo "🧩 Command: $START_CMD"

  {
    echo "========== [$SERVICE_NAME] $(date '+%F %T') START =========="
    echo "CMD: $START_CMD"
  } >> "$LOG_FILE"

  nohup env PYTHONUNBUFFERED=1 python -c "
import os
import shlex
import sys

cmd = shlex.split(sys.argv[1])
os.setsid()
os.execvp(cmd[0], cmd)
" "$START_CMD" >> "$LOG_FILE" 2>&1 &

  PID=$!
  echo "$PID" > "$PID_FILE"

  sleep 3

  if ps -p "$PID" > /dev/null 2>&1; then
    PGID=$(get_pgid)
    echo "✅ $SERVICE_NAME started (PID=$PID, PGID=$PGID)"
  else
    echo "❌ Failed to start $SERVICE_NAME"
    echo "========== [$SERVICE_NAME] $(date '+%F %T') START FAILED ==========" >> "$LOG_FILE"
    rm -f "$PID_FILE"
    return 1
  fi
}

stop() {
  if ! is_running; then
    if [ -f "$PID_FILE" ]; then
      echo "❌ $SERVICE_NAME not running (stale PID file)"
      rm -f "$PID_FILE"
    else
      echo "❌ $SERVICE_NAME not running"
    fi
    return 0
  fi

  PID=$(get_pid)
  PGID=$(get_pgid)

  echo "🟡 Stopping $SERVICE_NAME (PID=$PID, PGID=$PGID)..."

  {
    echo "========== [$SERVICE_NAME] $(date '+%F %T') STOP =========="
    echo "PID: $PID"
    echo "PGID: $PGID"
  } >> "$LOG_FILE"

  if [ -n "$PGID" ]; then
    kill -TERM -- "-$PGID" 2>/dev/null || kill -TERM "$PID" 2>/dev/null
  else
    kill -TERM "$PID" 2>/dev/null
  fi

  sleep 5

  if ps -p "$PID" > /dev/null 2>&1; then
    echo "⚠️ Force killing $SERVICE_NAME ..."
    echo "========== [$SERVICE_NAME] $(date '+%F %T') FORCE KILL ==========" >> "$LOG_FILE"

    if [ -n "$PGID" ]; then
      kill -KILL -- "-$PGID" 2>/dev/null || kill -9 "$PID" 2>/dev/null
    else
      kill -9 "$PID" 2>/dev/null
    fi
    sleep 1
  fi

  rm -f "$PID_FILE"
  echo "✅ $SERVICE_NAME stopped"
}

status() {
  if is_running; then
    PID=$(get_pid)
    PGID=$(get_pgid)
    CMD=$(ps -p "$PID" -o command=)
    echo "✅ $SERVICE_NAME is running"
    echo "   PID : $PID"
    echo "   PGID: $PGID"
    echo "   CMD : $CMD"
  else
    if [ -f "$PID_FILE" ]; then
      echo "❌ $SERVICE_NAME not running (stale PID file)"
    else
      echo "❌ $SERVICE_NAME not running"
    fi
  fi
}

restart() {
  echo "🔄 Restarting $SERVICE_NAME ..."
  stop
  sleep 1
  start
}

case "$ACTION" in
  start)
    start
    ;;
  stop)
    stop
    ;;
  restart)
    restart
    ;;
  status)
    status
    ;;
  *)
    echo "❌ Invalid action: $ACTION"
    echo "Usage: $0 {analyzer|ana|trade|tr} {start|stop|restart|status}"
    exit 1
    ;;
esac