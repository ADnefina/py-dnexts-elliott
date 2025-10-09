# demo_objgraph.py
import objgraph
import inspect

G = []  # 故意用全局列表“抓住”对象，模拟泄漏


class Blob:
    pass


def leak_some(n=10000):
    blobs = [Blob() for _ in range(n)]
    G.extend(blobs)  # 全局强引用，导致不释放


def main():
    objgraph.show_growth()  # 基线
    leak_some(10000)  # 做一次可疑操作
    objgraph.show_growth()  # 再看增长（Blob 应该会明显上升）

    def flt(o):
        return not (inspect.ismodule(o) or inspect.isframe(o) or inspect.isclass(o))

    sample = objgraph.by_type("Blob")[0]
    objgraph.show_backrefs(sample, max_depth=5, filter=flt, filename="images/backrefs.png")


if __name__ == "__main__":
    main()
