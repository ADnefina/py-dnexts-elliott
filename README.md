# py-dnexts-elliott

### 业务链路

1. build waves
1. precheck
1. rules
1. geometries
1. children
1. final result

### 同步脚本

将当前项目中的 Elliott 相关源码同步并覆盖到相邻的 `../py-dnexts-control` 项目：

```bash
python scripts/sync_elliott_to_control.py
```

先查看将要同步的文件，不实际写入：

```bash
python scripts/sync_elliott_to_control.py --dry-run
```

指定其他目标项目目录：

```bash
python scripts/sync_elliott_to_control.py --target-root /path/to/py-dnexts-control
python scripts/sync_elliott_to_control.py --target-root ../py-dnexts-control
python scripts/sync_elliott_to_control.py --target-root /Users/de/dewww/adnefina/py-dnexts-control
python scripts/sync_elliott_to_control.py --target-root ~/some/path/py-dnexts-control
```
