# command

grep -E "\[WARNING\]|\[INFO\]" 2025-09-15.log | grep "timeframe=1d" | grep "\[WARNING\]"
