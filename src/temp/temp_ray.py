import ray
import random
import time
from math import ceil

ray.init(ignore_reinit_error=True)

BATCH_SIZE = 1000


# ------------------- 非 Actor 基类 -------------------
class Base:
    """普通 Python 基类，包含 detect 公共逻辑"""

    def _check_children(self, waves, params, build_child_fn):
        """生成子节点并调度 detect"""
        if not waves or params.get("depth", 1) >= 5:
            # 到叶子节点，返回当前调用次数 = len(waves) 或 1
            return 1, [f"[Leaf] depth={params['depth']}, value={params['value']}"]

        children_futures = []
        for w in waves[:5]:  # 为演示限制每层展开 5 个
            child_actor = build_child_fn()
            _new_params = {"value": w, "depth": params["depth"] + 1, "size": 5000}
            children_futures.append(child_actor.detect.remote())

        # ray.get 等待子节点结果
        results = ray.get(children_futures)

        total_count = 0
        logs = []
        for count, log_list in results:
            total_count += count
            logs.extend(log_list)

        return total_count, logs


# ------------------- 远程函数 -------------------
@ray.remote
def find_waves_chunk(params, size):
    time.sleep(0.01)
    return [random.randint(1, 100) for _ in range(size)]


@ray.remote
def check_rules_chunk(waves):
    time.sleep(0.01)
    return [w for w in waves if w % 2 == 0]


# ------------------- Actor 子类 -------------------
@ray.remote
class A(Base):
    def detect(self, params):
        logs = [f"[A] detect called: depth={params['depth']}, value={params['value']}"]

        total_size = params.get("size", 10000)
        num_batches = ceil(total_size / BATCH_SIZE)

        # Step1: 分批生成 waves
        futures = [find_waves_chunk.remote(params, min(BATCH_SIZE, total_size - i * BATCH_SIZE)) for i in range(num_batches)]
        waves_batches = ray.get(futures)
        all_waves = [w for batch in waves_batches for w in batch]

        # Step2: 分批检查 rules
        num_rule_batches = ceil(len(all_waves) / BATCH_SIZE)
        rule_futures = [
            check_rules_chunk.remote(all_waves[i * BATCH_SIZE : (i + 1) * BATCH_SIZE]) for i in range(num_rule_batches)
        ]
        valid_batches = ray.get(rule_futures)
        valid_waves = [w for batch in valid_batches for w in batch]

        # 当前节点调用次数 = 1
        current_count = 1

        # Step3: 检查子节点
        def build_child():
            return random.choice([B.remote(), C.remote(), D.remote(), E.remote()])

        child_count, child_logs = self._check_children(valid_waves, params, build_child)

        # 汇总日志
        logs.extend(child_logs)
        return current_count + child_count, logs


# ------------------- 其他子类 -------------------
@ray.remote
class B(Base):
    def detect(self, params):
        logs = [f"[B] detect called: depth={params['depth']}, value={params['value']}"]
        return 1, logs


@ray.remote
class C(Base):
    def detect(self, params):
        logs = [f"[C] detect called: depth={params['depth']}, value={params['value']}"]
        return 1, logs


@ray.remote
class D(Base):
    def detect(self, params):
        logs = [f"[D] detect called: depth={params['depth']}, value={params['value']}"]
        return 1, logs


@ray.remote
class E(Base):
    def detect(self, params):
        logs = [f"[E] detect called: depth={params['depth']}, value={params['value']}"]
        return 1, logs


# ------------------- 测试 -------------------
if __name__ == "__main__":
    root = A.remote()
    params = {"value": 42, "depth": 1, "size": 5000}
    total_count, logs = ray.get(root.detect.remote(params))

    # 统一打印日志
    for log in logs:
        print(log)
    print("Total detect calls:", total_count)
