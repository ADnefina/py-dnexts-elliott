# Geometries

> 以下可以作为真实数据验证样本

## ❇️ Diagonal/1d

#### DIAGONAL / UPTREND #1

区间：2023-01-18 08:00:00 -> 2023-02-27 08:00:00
wave_option=[3, 3, 1, 0, 0]
子浪：

```
1: 2023-01-18 -> 2023-02-02
2: 2023-02-02 -> 2023-02-13
3: 2023-02-13 -> 2023-02-21
4: 2023-02-21 -> 2023-02-25
5: 2023-02-25 -> 2023-02-27
```

Diagonal 几何检查:

```python
{
    "check_diagonals_within_channel": True,
    "check_diagonals_within_channel_v2": True,
    "check_channel_lines_converge": True,
    "check_intersection_beyond_pattern": True,
    "result": True,
}
```

#### DIAGONAL / UPTREND #2

区间：2023-01-02 08:00:00 -> 2023-02-27 08:00:00
wave_option=[7, 3, 1, 0, 0]

子浪：

```
1: 2023-01-02 -> 2023-02-02
2: 2023-02-02 -> 2023-02-13
3: 2023-02-13 -> 2023-02-21
4: 2023-02-21 -> 2023-02-25
5: 2023-02-25 -> 2023-02-27
```

通过了全部 diagonal 几何检查。

## ❇️ Triangle/1d

#### TRIANGLE_CONTRACTING / DOWNTREND #1 收敛三角形

区间：2022-11-07 08:00:00 -> 2022-12-12 08:00:00
wave_option=[1, 2, 0, 0, 0]
子浪：

```
A: 2022-11-07 -> 2022-11-21
B: 2022-11-21 -> 2022-12-05
C: 2022-12-05 -> 2022-12-07
D: 2022-12-07 -> 2022-12-09
E: 2022-12-09 -> 2022-12-12
```

Triangle 几何检查:

```python
{
    "is_valid_channel": True,
    "is_all_waves_bcd_within_channel_tolerance": True,
    "is_wave_e_within_bd_channel_tolerance": True,
    "et_is_wave_a_within_ac_channel_tolerance": True,
    "is_valid_ct_et_intersections": True,
    "is_channel_intersection_within_future_limit": True,
    "result": True,
}
```

#### TRIANGLE_EXPANDING / UPTREND #2 扩张三角形

区间：2023-03-13 08:00:00 -> 2023-04-26 08:00:00
wave_option=[2, 1, 2, 1, 0]
子浪：

```
A: 2023-03-13 -> 2023-03-22
B: 2023-03-22 -> 2023-03-27
C: 2023-03-27 -> 2023-04-14
D: 2023-04-14 -> 2023-04-24
E: 2023-04-24 -> 2023-04-26
```

通过了 triangle 的全部几何检查。
