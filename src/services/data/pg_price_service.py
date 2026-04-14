from typing import Optional, Tuple
import pandas as pd
from sqlalchemy import text
from database import query_one_with_sql, query_with_pandas
import pydash as _

from enums.databases.enum_fetch_direction import EnumFetchDirection, is_valid_enum_fetch_direction
from dnextsutils import EnumTimeframe, is_valid_enum_timeframe, to_enum_timeframe
from enums.enum_wave_type import EnumWaveType, is_valid_enum_wave_type
from dnextsutils import DatetimeUtil
from utils.structure_util import StructureUtil
from dnextsutils import TimeframeUtil
from dnextsutils import LogUtil
from dnextsutils import SysUtil


#
#   class .
#
class PgPriceService:
    def __init__(self):
        pass

    def query_dataframe_by_latest_timestamp(
        self,
        pair: str,
        exchange: str,
        wave_type: EnumWaveType,
        timeframe: str | EnumTimeframe,
        latest_timestamp: int = 0,
    ) -> pd.DataFrame:
        """
        从指定的时间戳开始，向后获取指定数量的数据。
        """
        if not _.is_string(pair) or _.is_empty(pair):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid pair: {pair}")

        if not _.is_string(exchange) or _.is_empty(exchange):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid exchange: {exchange}"
            )

        timeframe = to_enum_timeframe(timeframe)
        if not is_valid_enum_wave_type(wave_type):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid wave_type: {wave_type}"
            )
        if not is_valid_enum_timeframe(timeframe):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timeframe: {timeframe}"
            )

        #   通过 timeframe 先获取 window size，再得到 limit
        win_size_min, win_size_max = StructureUtil.get_safe_candle_range(wave_type=wave_type, timeframe=timeframe)
        if 0 == win_size_max:
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 failed to calc windowSize by timeframe: {timeframe}"
            )

        #   返回查询结果
        df = self.query_dataframe(
            pair=pair,
            exchange=exchange,
            timeframe=timeframe.value,
            timestamp_start=0,
            timestamp_end=latest_timestamp,
            offset=0,
            limit=win_size_max,
            fetch_direction=EnumFetchDirection.TAIL,  #   从最后取数据，但是返回结果是正序的
        )
        if isinstance(df, pd.DataFrame) and len(df) >= win_size_min:
            return df

        # 返回空的 DataFrame
        return pd.DataFrame()

    def query_dataframe(
        self,
        pair: str,
        exchange: str,
        timeframe: str | EnumTimeframe,
        timestamp_start: int = 0,
        timestamp_end: int = 0,
        offset: int = 0,
        limit: int = 300,
        fetch_direction: EnumFetchDirection = EnumFetchDirection.TAIL,
    ) -> pd.DataFrame:
        """
        get price list

        Args:
            pair (str): 交易对，例如：BTC/USDT
            exchange 交易所，例如：binance
            timeframe 时间周期，例如：1d, 4h, 1h
            offset 查询结果的开始 offset 便宜值，从 0 开始
            limit 查询结果的最大行数
        Returns:
            (pd.DataFrame): 返回按照 timestamp 字段值从小到大排序的 pandas DataFrame 数组
        """
        if not _.is_string(pair) or _.is_empty(pair):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid pair: {pair}")

        if not _.is_string(exchange) or _.is_empty(exchange):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid exchange: {exchange}"
            )

        timeframe = to_enum_timeframe(timeframe)
        if not is_valid_enum_timeframe(timeframe):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timeframe: {timeframe}"
            )

        if not is_valid_enum_fetch_direction(fetch_direction):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid sortOrder: {fetch_direction}"
            )

        #
        sql = """
            SELECT timestamp, open, high, low, close FROM prices
            WHERE pair = %(pair)s
            AND exchange = %(exchange)s
            AND timeframe = %(timeframe)s
        """
        params = {
            "pair": pair.strip().lower(),
            "exchange": exchange.strip().lower(),
            "timeframe": timeframe.value.strip().lower(),
            "limit": int(limit),
            "offset": int(offset),
        }

        #   确定从数据库的开头还是后面取数据
        #   但是，数据最终都是按照时间戳正序排列（从小到大）后返回
        sortBy = "DESC"
        if EnumFetchDirection.HEAD == fetch_direction:
            sortBy = "ASC"

        #
        if DatetimeUtil.is_valid_millisecond_timestamp(timestamp_start):
            sql += " AND timestamp >= %(start_timestamp)s "
            params["start_timestamp"] = int(timestamp_start)
        if DatetimeUtil.is_valid_millisecond_timestamp(timestamp_end):
            sql += " AND timestamp <= %(end_timestamp)s "
            params["end_timestamp"] = int(timestamp_end)

        #
        sql += f" ORDER BY timestamp {sortBy} LIMIT %(limit)s OFFSET %(offset)s"

        #
        df = query_with_pandas(sql=sql, params=params)

        #   如果 df 非空，添加 date 字段
        if not df.empty and "timestamp" in df.columns:
            #   按照 timestamp 从小到大顺序（ascending=True）重新排序，重新构建索引（.reset_index(drop=True)）
            df = df.sort_values(by="timestamp", ascending=True).reset_index(drop=True)

            #   转换 timestamp（单位为毫秒）为 datetime.date
            # df["date"] = pd.to_datetime(df["timestamp"], unit="ms").dt.date

        #   返回查询结果
        return df

    #   获取 dataframe 数量
    def query_dataframe_count(
        self,
        pair: str,
        exchange: str,
        timeframe: str | EnumTimeframe,
        timestamp_start: int,
        timestamp_end: int,
    ) -> pd.DataFrame:
        if not _.is_string(pair) or _.is_empty(pair):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid pair: {pair}")
        if not _.is_string(exchange) or _.is_empty(exchange):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid exchange: {exchange}"
            )
        if not TimeframeUtil.is_valid_timeframe(timeframe):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timeframe: {timeframe}"
            )
        if not DatetimeUtil.is_valid_millisecond_timestamp(timestamp_end):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timestamp_end: {timestamp_end}"
            )

        sql = """
            SELECT COUNT(*) AS count FROM prices
            WHERE pair = :pair
            AND exchange = :exchange
            AND timeframe = :timeframe
            AND timestamp <= :timestamp_end
        """
        params = {
            "pair": pair.strip().lower(),
            "exchange": exchange.strip().lower(),
            "timeframe": timeframe.strip().lower(),
            "timestamp_end": int(timestamp_end),
        }

        if DatetimeUtil.is_valid_millisecond_timestamp(timestamp_start):
            sql += " AND timestamp >= :timestamp_start "
            params["timestamp_start"] = int(timestamp_start)

        try:
            result = query_one_with_sql(sql=text(sql), params=params)
            if result and _.is_number(result.count):
                return int(result.count)
        except Exception as e:
            LogUtil.exception(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 exception : ", str(e))

        return None

    #
    #   获取小于 timestamp 的剩余数据数量，以及上一个 timestamp
    #
    def query_previous_scan_state(
        self,
        pair: str,
        exchange: str,
        timeframe: str,
        timestamp: int,
    ) -> Tuple[Optional[int], Optional[int]]:
        """
        返回小于 timestamp 的数据数量，以及小于 timestamp 的最大 timestamp。

        Returns:
            previous_count, previous_timestamp
        """
        if not _.is_string(pair) or _.is_empty(pair):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid pair: {pair}")

        if not _.is_string(exchange) or _.is_empty(exchange):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid exchange: {exchange}"
            )

        if not TimeframeUtil.is_valid_timeframe(timeframe):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timeframe: {timeframe}"
            )

        if not DatetimeUtil.is_valid_millisecond_timestamp(timestamp):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timestamp: {timestamp}"
            )

        sql = text(
            """
            SELECT
                COUNT(*) AS previous_count,
                MAX(timestamp) AS previous_timestamp
            FROM prices
            WHERE pair = :pair
            AND exchange = :exchange
            AND timeframe = :timeframe
            AND timestamp < :timestamp
            """
        )
        params = {
            "pair": pair.strip().lower(),
            "exchange": exchange.strip().lower(),
            "timeframe": timeframe.strip().lower(),
            "timestamp": int(timestamp),
        }

        try:
            result = query_one_with_sql(sql=sql, params=params)
            if result:
                previous_count = int(result.previous_count) if _.is_number(result.previous_count) else None
                previous_timestamp = (
                    int(result.previous_timestamp)
                    if _.is_number(result.previous_timestamp)
                    and DatetimeUtil.is_valid_millisecond_timestamp(result.previous_timestamp)
                    else None
                )
                return previous_count, previous_timestamp
        except Exception as e:
            LogUtil.exception(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 exception : ", str(e))

        return None, None

    #
    #   获取小于 timestamp 的剩余数据的数量
    #
    def query_previous_count(self, pair: str, exchange: str, timeframe: str, timestamp: int) -> Optional[int]:
        if not _.is_string(pair) or _.is_empty(pair):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid pair: {pair}")

        if not _.is_string(exchange) or _.is_empty(exchange):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid exchange: {exchange}"
            )

        if not TimeframeUtil.is_valid_timeframe(timeframe):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timeframe: {timeframe}"
            )

        sql = text(
            """
            SELECT COUNT(*) AS count FROM prices
            WHERE pair = :pair
            AND exchange = :exchange
            AND timeframe = :timeframe
            AND timestamp < :timestamp
        """
        )
        params = {
            "pair": pair.strip().lower(),
            "exchange": exchange.strip().lower(),
            "timeframe": timeframe.strip().lower(),
            "timestamp": int(timestamp),
        }

        try:
            result = query_one_with_sql(sql=sql, params=params)
            if result and _.is_number(result.count):
                return int(result.count)
        except Exception as e:
            LogUtil.exception(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 exception : ", str(e))

        return None

    #
    #   获取最新的 timestamp
    #
    # @profile
    def query_latest_timestamp(
        self,
        pair: str,
        exchange: str,
        timeframe: str,
    ) -> Optional[int]:
        if not _.is_string(pair) or _.is_empty(pair):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid pair: {pair}")

        if not _.is_string(exchange) or _.is_empty(exchange):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid exchange: {exchange}"
            )

        if not TimeframeUtil.is_valid_timeframe(timeframe):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timeframe: {timeframe}"
            )

        sql = text(
            """
            SELECT timestamp FROM prices
            WHERE pair = :pair
            AND exchange = :exchange
            AND timeframe = :timeframe
            ORDER BY timestamp DESC
            LIMIT 1
        """
        )
        params = {
            "pair": pair.strip().lower(),
            "exchange": exchange.strip().lower(),
            "timeframe": timeframe.strip().lower(),
        }

        try:
            result = query_one_with_sql(sql=sql, params=params)
            if result and _.is_number(result.timestamp):
                timestamp = int(result.timestamp)
                del result  #   释放内存
                #
                return timestamp if timestamp > 0 else None
        except Exception as e:
            LogUtil.exception(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 exception : ", str(e))

        return None

    #
    #   获取上一个 timestamp，同一时间窗口内的更小的 timestamp
    #
    def query_previous_timestamp(self, pair: str, exchange: str, timeframe: str, timestamp: int) -> Optional[int]:
        if not _.is_string(pair) or _.is_empty(pair):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid pair: {pair}")

        if not _.is_string(exchange) or _.is_empty(exchange):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid exchange: {exchange}"
            )

        if not TimeframeUtil.is_valid_timeframe(timeframe):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timeframe: {timeframe}"
            )

        sql = text(
            """
            SELECT timestamp FROM prices
            WHERE pair = :pair
            AND exchange = :exchange
            AND timeframe = :timeframe
            AND timestamp < :timestamp
            ORDER BY timestamp DESC
            LIMIT 1
        """
        )
        params = {
            "pair": pair.strip().lower(),
            "exchange": exchange.strip().lower(),
            "timeframe": timeframe.strip().lower(),
            "timestamp": int(timestamp),
        }

        try:
            result = query_one_with_sql(sql=sql, params=params)
            if result and _.is_number(result.timestamp):
                return int(result.timestamp)
        except Exception as e:
            LogUtil.exception(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 exception : ", str(e))

        return None

    #
    #   获取下一个 timestamp，同一时间窗口内的更大的 timestamp
    #
    def query_next_timestamp(self, pair: str, exchange: str, timeframe: str, timestamp: int) -> Optional[int]:
        if not _.is_string(pair) or _.is_empty(pair):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid pair: {pair}")

        if not _.is_string(exchange) or _.is_empty(exchange):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid exchange: {exchange}"
            )

        if not TimeframeUtil.is_valid_timeframe(timeframe):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 invalid timeframe: {timeframe}"
            )

        sql = text(
            """
            SELECT * FROM prices
            WHERE pair = :pair
            AND exchange = :exchange
            AND timeframe = :timeframe
            AND timestamp > :timestamp
            ORDER BY timestamp ASC
            LIMIT 1
        """
        )
        params = {
            "pair": pair.strip().lower(),
            "exchange": exchange.strip().lower(),
            "timeframe": timeframe.strip().lower(),
            "timestamp": int(timestamp),
        }

        try:
            result = query_one_with_sql(sql=sql, params=params)
            if result and _.is_number(result["timestamp"]):
                return int(result["timestamp"])
        except Exception as e:
            LogUtil.exception(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 📀 exception : ", str(e))

        return None
