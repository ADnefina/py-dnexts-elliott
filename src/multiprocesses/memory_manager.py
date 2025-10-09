import objgraph
import inspect
import os
import tracemalloc


def monitor_memory_growth(main_func, growth_limit=5, max_depth=5, out_dir="images"):
    """
    监控 main_func 前后内存对象增长，输出增长对象的来源与引用链
    """
    os.makedirs(out_dir, exist_ok=True)

    tracemalloc.start()

    print("=== 基线（执行前） ===")
    objgraph.show_growth(limit=growth_limit)

    snapshot_before = tracemalloc.take_snapshot()
    main_func()
    snapshot_after = tracemalloc.take_snapshot()

    print("\n=== 执行后增长榜 ===")
    growth_list = objgraph.growth(limit=growth_limit)
    for tname, count, delta in growth_list:
        print(f"{tname:<30} count={count:<10} delta=+{delta}")

    if not growth_list:
        print("没有检测到对象增长。")
        return

    # 比较内存分配位置
    stats = snapshot_after.compare_to(snapshot_before, "lineno")
    print("\n=== 主要内存分配位置（按增量排序） ===")
    for stat in stats[:10]:
        print(stat)

    # 对前几个增长类型做详细分析
    for tname, _, _ in growth_list[: min(growth_limit, 3)]:
        suspects = objgraph.by_type(tname)
        if not suspects:
            continue

        print(f"\n--- 分析类型: {tname} (实例数={len(suspects)}) ---")

        # 尝试找一个引用链（从 GC roots 到该对象）
        sample = suspects[0]
        chain = objgraph.find_backref_chain(sample, objgraph.is_proper_module, max_depth=max_depth)  # 只找“可见模块”引用链
        print("引用链:")
        for i, link in enumerate(chain):
            print(f"  {i}: {repr(link)}")

        # 输出反向引用图
        def flt(o):
            return not (inspect.ismodule(o) or inspect.isframe(o) or inspect.isclass(o))

        out_path = os.path.join(out_dir, f"{tname}_backrefs.png")
        objgraph.show_backrefs(sample, max_depth=max_depth, filter=flt, too_many=10, filename=out_path)
        print(f"反向引用图已保存到: {out_path}")
