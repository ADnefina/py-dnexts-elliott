from io import StringIO
import numpy as np
import pandas as pd


class PriceUtil:

    @staticmethod
    def read_tsohlcv(data: str):
        """
        data 数据格式：
        | timestamp  | open     | high     | low      | close    | volume |
        | ---------- | -------- | -------- | -------- | -------- | ------ |
        | 1690000000 | 30000.00 | 31000.00 | 29500.00 | 30500.00 | 1000   |
        | 1690600000 | 30500.00 | 31500.00 | 30000.00 | 31000.00 | 1100   |
        | 1691200000 | 31000.00 | 32000.00 | 30500.00 | 31500.00 | 1200   |
        | 1691800000 | 31500.00 | 32500.00 | 31000.00 | 32000.00 | 1300   |
        | 1692400000 | 32000.00 | 33000.00 | 31500.00 | 32500.00 | 1400   |
        | 1693000000 | 32500.00 | 33500.00 | 32000.00 | 33000.00 | 1500   |
        | 1693600000 | 33000.00 | 34000.00 | 32500.00 | 33500.00 | 1600   |
        | 1694200000 | 33500.00 | 34500.00 | 33000.00 | 34000.00 | 1700   |
        | 1694800000 | 34000.00 | 35000.00 | 33500.00 | 34500.00 | 1800   |
        | 1695400000 | 34500.00 | 35500.00 | 34000.00 | 35000.00 | 1900   |
        """
        # 1. 先处理每行，去掉行首尾的空格和制表符
        lines = [line.strip() for line in data.splitlines() if line.strip()]

        # 2. 将处理后的字符串重新组合成一个字符串
        clean_data = "\n".join(lines)

        # 3. 读取 CSV
        df = pd.read_csv(StringIO(clean_data), sep="|", skiprows=[1], engine="python")

        # 4. 去掉每列首尾空格
        df.columns = df.columns.str.strip()
        df = df.apply(lambda x: x.str.strip() if x.dtype == "object" else x)

        # 5. 删除全为空的列（首尾 Markdown 竖线导致）
        df = df.dropna(axis=1, how="all")

        # 6. 处理 timestamp
        def convert_timestamp(x):
            try:
                # 如果是纯数字，可能是秒级
                if str(x).isdigit():
                    ts = int(x)
                    # 判断是否已经是毫秒
                    return ts if ts > 10**12 else ts * 1000
                else:
                    # 解析日期字符串 -> 毫秒级
                    return int(pd.to_datetime(x).timestamp() * 1000)
            except Exception:
                return pd.NaT

        df["timestamp"] = df["timestamp"].apply(convert_timestamp).astype("int64")

        # 7. 转换其他字段类型
        df = df.astype(
            {
                "timestamp": int,
                "open": float,
                "high": float,
                "low": float,
                "close": float,
                "volume": int,
            }
        )

        return df

    #   pd.DataFrame 转成 Markdown 表格字符串
    @staticmethod
    def dataframe_to_markdown(df: pd.DataFrame) -> str:
        if not isinstance(df, pd.DataFrame):
            return None

        #   保留两位小数
        df_str = df.copy()

        # timestamp -> 毫秒级时间戳（整数）
        if not np.issubdtype(df_str["timestamp"].dtype, np.integer):
            df_str["timestamp"] = pd.to_datetime(df_str["timestamp"]).astype(np.int64) // 10**6

        # 如果没有 volume 列，增加默认值 0
        if "volume" not in df_str.columns:
            df_str["volume"] = 0.0

        # | timestamp     |    open |    high |    low |   close |  volume |
        for col in ["open", "high", "low", "close", "volume"]:
            if col in df_str.columns:
                df_str[col] = df_str[col].map(lambda x: f"{x:.2f}")

        # 保证 timestamp 没有小数
        df_str["timestamp"] = df_str["timestamp"].astype(str)

        # 使用 | 分隔，并拼接成字符串
        header = "| " + " | ".join(df_str.columns) + " |"
        separator = "| " + " | ".join(["-------:" for _ in df_str.columns]) + " |"
        rows = ["| " + " | ".join(map(str, row)) + " |" for row in df_str.values]
        #
        return "\n".join([header, separator] + rows)
