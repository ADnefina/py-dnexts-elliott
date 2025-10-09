import os

#   QiXings-MacBook-Air.local
nodename = os.uname().nodename

WORKER_ID = f"worker-{os.getpid()}@{nodename}"
print(f"WORKER_ID={WORKER_ID}")
