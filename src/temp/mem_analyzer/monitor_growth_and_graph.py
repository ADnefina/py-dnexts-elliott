import sys
import os

# 自动把 src 目录加入 sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src")))


from multiprocesses.memory_manager import monitor_memory_growth

# ===== 下面是你的 main() 示例 =====

G = []


class Blob:
    pass


def leak_some(n=1000):
    blobs = [Blob() for _ in range(n)]
    G.extend(blobs)  # 故意制造泄漏


def main():
    leak_some(10000)


# ===== 调用自动监控 =====
if __name__ == "__main__":
    monitor_memory_growth(main, growth_limit=10, max_depth=5)
