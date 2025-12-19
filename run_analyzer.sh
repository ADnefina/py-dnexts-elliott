# 确保 logs 目录存在
mkdir -p logs

nohup python -u -O src/main_analyzer.py > logs/run-analyzer-$(date +%Y%m%d).run.log 2>&1 &
