#!/bin/bash

echo "===== macOS 垃圾文件扫描（仅查询，不删除） ====="
echo ""

# 定义常见垃圾目录（安全可删）
TARGETS=(
    "$HOME/Library/Caches"
    "$HOME/Library/Logs"
    "$HOME/.Trash"
    "/Library/Caches"
    "/System/Library/Caches"          # 只读系统目录，通常不可删，但可计算大小
    "/private/var/log"
    "/private/var/tmp"
    "/private/tmp"
)

total_size=0

function readable_size() {
    num=$1
    echo $(/usr/bin/awk -v n=$num 'BEGIN {
        split("B KB MB GB TB", unit);
        i=1;
        while(n>=1024 && i<5) { n/=1024; i++ }
        printf "%.2f %s", n, unit[i];
    }')
}

for path in "${TARGETS[@]}"; do
    if [ -d "$path" ]; then
        size_bytes=$(du -sk "$path" 2>/dev/null | awk '{print $1}')
        size_bytes=$(( size_bytes * 1024 ))  # du -k 的单位是 KB
        
        echo "$(readable_size $size_bytes)    $path"
        total_size=$(( total_size + size_bytes ))
    else
        echo "跳过：$path （不存在）"
    fi
done

echo ""
echo "--------------------------------------------"
echo "垃圾文件总大小：$(readable_size $total_size)"
echo "--------------------------------------------"
echo ""
