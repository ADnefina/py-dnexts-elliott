#!/bin/bash

# 要杀掉的 Python 文件路径数组
targets=(
    "src/main_analyzer.py",
    "src/main_trade.py"
)


echo "==== 开始清理进程 ===="

for target in "${targets[@]}"; do
    echo
    echo "🔍 查找进程: $target"

    # 查找匹配的进程
    procs=$(ps aux | grep "python -u -O $target" | grep -v grep)

    if [ -z "$procs" ]; then
        echo "⚪ 未找到运行中的 $target 进程"
        continue
    fi

    echo "🟡 找到以下进程:"
    echo "$procs" | awk '{print "  PID="$2, "CMD="$11, $12, $13, $14, $15}'

    # 获取 PID 列表
    pids=$(echo "$procs" | awk '{print $2}')

    echo "🛑 结束进程 PID: $pids"
    echo "$pids" | xargs -r kill -9

    # 再次确认是否已杀干净
    sleep 0.5
    remain=$(ps aux | grep "python -u -O $target" | grep -v grep)
    if [ -z "$remain" ]; then
        echo "✅ $target 已全部终止"
    else
        echo "❌ 以下进程未能杀掉，请检查："
        echo "$remain"
    fi
done

echo
echo "🧹 清理 multiprocessing.spawn 残余进程..."
spawn_procs=$(ps aux | grep "python -c from multiprocessing.spawn" | grep -v grep)
if [ -n "$spawn_procs" ]; then
    echo "🟡 找到以下 spawn 进程:"
    echo "$spawn_procs" | awk '{print "  PID="$2, "CMD="$11, $12, $13, $14, $15}'
    echo "$spawn_procs" | awk '{print $2}' | xargs -r kill -9
    echo "✅ multiprocessing.spawn 残余进程已清理"
else
    echo "⚪ 无 spawn 残余进程"
fi

echo
echo
echo "🧹 ray stop"
ray stop

echo
echo "==== 清理完成 ===="




# 找到父进程 PID
#PPID=$(ps -ef | grep "main_analyzer.py" | grep -v grep | awk '{print $2}')

# 杀掉整个进程组
# for pid in $PPID; do
#     kill -9 -$pid
# done

# view all python
# for Linux
# ps -ef --forest | grep "main_analyzer.py"

# view all python
# for Mac
#ps -ef | grep python



