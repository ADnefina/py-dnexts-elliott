#!/bin/bash

clear

# 隐藏光标
tput civis

# 捕获 Ctrl+C，确保恢复光标
trap "tput cnorm; echo; exit" SIGINT

while true; do
    count=$(ps aux | grep '[p]ython' | wc -l)

    # \r 回到行首，\033[K 清除光标到行尾的内容
    printf "\rRunning Python processes: %d\033[K" "$count"

    sleep 1
done
