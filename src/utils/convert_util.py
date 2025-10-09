import math
import re


class ConvertUtil:

    @staticmethod
    def to_string(value: any, defaultVal: str = "") -> str:
        try:
            return str(value)
        except Exception:
            return defaultVal

    @staticmethod
    def to_float(value, default=math.nan) -> float:
        """
        尝试将任意值转换为 float。
        清除多余空格、货币符号等，如果转换失败返回默认值。
        """
        if isinstance(value, str):
            value = value.strip()
            value = re.sub(r"[^\d\.\-]", "", value)  # 只保留数字、小数点、负号

        try:
            return float(value)
        except (ValueError, TypeError):
            return default

    @staticmethod
    def to_int(value, default=0) -> int:
        """
        尝试将任意值转换为 int。
        清除多余空格、货币符号等，如果转换失败返回默认值。
        """
        if isinstance(value, str):
            value = value.strip()
            value = re.sub(r"[^\d\.\-]", "", value)

        try:
            return int(float(value))  # 先转成 float 再转 int（处理 '100.5'）
        except (ValueError, TypeError):
            return default

    @staticmethod
    def to_bool(value, default=False) -> bool:
        """
        将各种值转换为布尔值。
        支持字符串、数字、None 等，默认值可设定。
        """
        if isinstance(value, bool):
            return value

        if isinstance(value, (int, float)):
            return value != 0

        if isinstance(value, str):
            value = value.strip().lower()
            if value in {"true", "yes", "y", "1", "on"}:
                return True
            elif value in {"false", "no", "n", "0", "off", ""}:
                return False

        return default  # 对于无法识别的情况

    @staticmethod
    def short_id(num: int, base: int = 62) -> str:
        """
        将整数转换为指定进制的短字符串表示，用于生成唯一标识。

        参数:
            num (int): 要转换的整数，例如 id(self)，必须是非负整数。
            base (int, 可选): 进制，默认 62。
                常用取值：
                    2  : 二进制
                    8  : 八进制
                    10 : 十进制
                    16 : 十六进制
                    36 : 数字 + 小写字母
                    62 : 数字 + 大小写字母
                取值范围: 2 <= base <= 62（字符集长度决定最大值）

        返回:
            str: 对应进制的字符串表示

        示例:
            >>> short_id(123456)
            'w7e'
            >>> short_id(123456, base=16)
            '1e240'
        """
        if num < 0:
            raise ValueError("num 必须是非负整数")

        chars = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        if not (2 <= base <= len(chars)):
            raise ValueError(f"base 必须在 2 到 {len(chars)} 之间")

        if num == 0:
            return "0"

        result = ""
        while num > 0:
            num, rem = divmod(num, base)
            result = chars[rem] + result
        return result
