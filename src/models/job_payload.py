import copy
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Self, Tuple, Union

import numpy as np


from dnextsutils.enums import DNextsEnumMarketTrend, is_valid_dnexts_enum_market_trend
from dnextsutils.enums import DNextsEnumSubwaveLabel, is_valid_dnexts_enum_subwave_label, to_dnexts_enum_subwave_label
from dnextsutils.enums import DNextsEnumWaveCategory, is_valid_dnexts_enum_wave_category
from dnextsutils.enums import DNextsEnumWaveSubdivision
from dnextsutils.enums import DNextsEnumWaveType, get_dnexts_subwave_size_by_wave_type, is_valid_dnexts_enum_wave_type
from models.derivable_dataclass import DerivableDataclass
from dnextsutils.enums import DNextsEnumTimeframe, to_dnexts_enum_timeframe
from dnextsutils.enums import is_valid_dnexts_enum_timeframe
from dnextsutils.utils import DNextsSysUtil
from dnextsutils.utils import DNextsTypeUtil


@dataclass
class JobPayload(DerivableDataclass):

    #   结构化日志上下文。
    #   这些字段只用于跨进程日志关联，不参与 JobCacheKeyUtil.build()。
    #   Ray worker 会序列化 JobPayload，因此把 scan/attempt id 放在 payload
    #   上可以保证子任务日志仍能追溯到外层扫描。
    log_run_id: Optional[str] = None
    log_scan_id: Optional[str] = None
    log_attempt_id: Optional[str] = None

    #   当前 detect job 使用的计算窗口
    #   compute_window_level:
    #       fast / normal / deep / fixed
    #
    #   compute_window_min:
    #       该 structure 的最小构成窗口。
    #
    #   compute_window_max:
    #       当前 detect attempt 使用的最大扫描窗口。
    #       非固定区间取数时使用；固定 timestamp_start/end 时通常不会用到。
    compute_window_level: Optional[str] = None
    compute_window_min: Optional[int] = None
    compute_window_max: Optional[int] = None

    #   market trend, wave category, wave type
    market_trend: DNextsEnumMarketTrend = DNextsEnumMarketTrend.UPTREND
    wave_category: DNextsEnumWaveCategory = None
    wave_type: DNextsEnumWaveType = None

    #   structure config
    pair: str = None  #   其实是 pair : BTC/USDT，真正的 symbol 是 BTCUSDT
    exchange: str = None
    timeframe: DNextsEnumTimeframe = None
    timeframe_stop: DNextsEnumTimeframe = None
    skip: int = None

    #   开始-结束时间
    timestamp_start: int = 0
    timestamp_end: int = 0

    #
    #   指定某个 timeframe 的波浪转折点
    #   {
    #       DNextsEnumTimeframe.ONE_WEEK : [1,2,3]
    #   }
    #
    pivot_timestamp_dict: Optional[Dict[DNextsEnumTimeframe, List[int]]] = None

    #
    child_timeframe: DNextsEnumTimeframe = None  #   相对于父浪自身的 timeframe
    child_label: DNextsEnumSubwaveLabel = None  #   相对于父浪的自身的 label

    job_id: int = None  #   analysis_jobs.id
    parent_candidate_id: int = None  #   analysis_candidates.id
    parent_job_id: int = None  #   analysis_jobs.id

    @property
    def symbol(self):
        if not isinstance(self.pair, str) or not bool(self.pair.strip()):
            return None

        if "/" in self.pair:
            base_asset, quote_asset = self.pair.split("/")
            return base_asset + quote_asset
        else:
            return self.pair

    #
    #   基于当前对象派生子对象
    #
    def derive_child(self, child_label: DNextsEnumSubwaveLabel, **changes) -> Self:
        """
        Params:
            child_label  - 相对于父浪的自身的 label，例如：1，2，3，4，5，A，X 等
        Returns:
            JobPayload
        """
        full_method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not is_valid_dnexts_enum_market_trend(self.market_trend):
            raise ValueError(f"{ full_method_name } :: invalid child.market_trend")
        if not is_valid_dnexts_enum_subwave_label(child_label):
            raise ValueError(
                f"{ full_method_name } :: invalid child_wave_num, it must be one of 1, 2, 3, 4, 5 or an valid DNextsEnumSubwaveLabel item"
            )

        #   1. 调用基类 derive 生成一个新对象
        child = super().derive(**changes)
        child.child_label = to_dnexts_enum_subwave_label(child_label)

        #
        #   上涨趋势中：
        #   - 偶数的子浪是 下跌趋势 📉
        #   - 奇数的子浪是 上涨趋势
        #   下跌趋势中：
        #   - 偶数的子浪是 上涨趋势 📈
        #   - 奇数的子浪是 下降趋势
        #
        #   结论：无论是上涨还是下跌趋势，只要是偶数子浪，子浪的趋势反转
        #
        if 0 == child.child_label.wave_number % 2:
            child.market_trend = child.market_trend.opposite()

        #
        return child

    #
    #   序列化成 dict
    #
    def to_dict(self) -> Dict[str, Any]:
        result = {}
        for field_name in self.__dataclass_fields__:
            val = getattr(self, field_name)

            if isinstance(val, (np.integer,)):
                val = int(val)
            if isinstance(val, (np.floating,)):
                val = float(val)

            result[field_name] = val
        return result

    #
    #   反序列化为类实例
    #
    @classmethod
    def from_dict(cls, data):
        if isinstance(data, cls):
            return data
        #
        return cls(**{field_name: data.get(field_name) for field_name in cls.__dataclass_fields__})

    #
    #   序列化成 JSON 字符串
    #
    def to_json(self):
        try:
            return json.dumps(self.to_dict())
        except Exception as e:
            print(f"{self.__class__.__name__}.to_json error: {e}")
            return None

    #
    #   从 JSON 字符串开始反序列化为类实例
    #
    @classmethod
    def from_json(cls, val):
        try:
            if isinstance(val, cls):
                return val
            if isinstance(val, dict):
                return cls.from_dict(val)
            #
            data = json.loads(val)
            return cls.from_dict(data)
        except Exception as e:
            print(f"{cls.__name__}.from_json error: {e}")
            return None

    #
    #   to lower case
    #
    def lower_cases(self):
        self.pair = self.pair.lower() if self.pair is not None else None
        self.exchange = self.exchange.lower() if self.exchange is not None else None

    #
    #   is valid
    #
    def validate(self) -> Optional[str]:
        """
        Returns:
            None    - 验证成功
            err     - 验证错误信息
        """
        full_method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not is_valid_dnexts_enum_market_trend(self.market_trend):
            return f"{ full_method_name } :: invalid market_trend, {self.market_trend}"
        if self.wave_category is not None and not is_valid_dnexts_enum_wave_category(self.wave_category):
            return f"{ full_method_name } :: invalid wave_category, {self.wave_category}"
        if not is_valid_dnexts_enum_wave_type(self.wave_type):
            return f"{ full_method_name } :: invalid wave_type, {self.wave_type}"

        if not DNextsTypeUtil.is_non_empty_str(self.pair):
            return f"{ full_method_name } :: invalid pair, {self.pair}"
        if not DNextsTypeUtil.is_non_empty_str(self.exchange):
            return f"{ full_method_name } :: invalid exchange, {self.exchange}"
        if not is_valid_dnexts_enum_timeframe(self.timeframe):
            return f"{ full_method_name } :: invalid timeframe, {self.timeframe}"
        if not is_valid_dnexts_enum_timeframe(self.timeframe_stop):
            return f"{ full_method_name } :: invalid timeframe_stop, {self.timeframe_stop}"
        if not DNextsTypeUtil.is_int(self.skip) or self.skip <= 0:
            return f"{ full_method_name } :: invalid skip, {self.skip}"

        if not DNextsTypeUtil.is_int(self.timestamp_start):
            return f"{ full_method_name } :: invalid timestamp_start, {self.timestamp_start}"
        if not DNextsTypeUtil.is_int(self.timestamp_end):
            return f"{ full_method_name } :: invalid timestamp_end, {self.timestamp_end}"

        #
        return None

    #
    #   计算 hash（去掉 job_id，key 排序）
    #
    def sha256(self):
        err = self.validate()
        if err is not None:
            raise ValueError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: validation failed, error: {err}"
            )

        #   以排序后的 key 顺序转成 JSON 字符串
        json_str = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(json_str.encode("utf-8")).hexdigest()

    #
    #   根据 timeframe 获取 pivot_timestamps 列表
    #
    def get_pivot_timestamps(
        self,
        timeframe: Union[DNextsEnumTimeframe, str] = None,
    ) -> Optional[List[int]]:
        """
        根据 DNextsEnumTimeframe 或其字符串值获取对应的 list
        如果 key 不存在，返回空 list

        Params:
            timeframe   - if not specified, timeframe is set to self.timeframe
        """
        if not isinstance(self.pivot_timestamp_dict, dict):
            return None

        timeframe = to_dnexts_enum_timeframe(timeframe or self.timeframe)
        if not is_valid_dnexts_enum_timeframe(timeframe):
            return None

        #   获取子浪个数
        subwave_size = get_dnexts_subwave_size_by_wave_type(wave_type=self.wave_type)
        pivot_timestamps = self.pivot_timestamp_dict.get(timeframe, None)
        if DNextsTypeUtil.is_int(subwave_size) and JobPayload.is_valid_pivot_timestamps(pivot_timestamps):
            if subwave_size == len(pivot_timestamps):
                return pivot_timestamps
        #
        return None

    #
    #   检查是否是 np.ndarray 数组，并且包含 4 或者 6 个有效的毫秒级时间戳
    #
    @staticmethod
    def is_valid_pivot_timestamps(arr: Union[List, Tuple, np.ndarray]) -> bool:

        #   深拷贝
        arr_check = copy.copy(arr)

        # 1. 如果是 list / tuple，先转换为 np.ndarray
        if isinstance(arr_check, (list, tuple)):
            try:
                arr_check = np.array(arr_check)
            except Exception:
                return False

        # 3. 类型检查
        if not isinstance(arr_check, np.ndarray):
            return False

        # 4. 非空检查
        if arr_check.size == 0:
            return False

        # 5. 长度检查（3 或 5）
        # 3个或者5个单一波浪结束的时间戳
        if arr_check.shape[0] not in (3, 5):
            return False

        # 6. 元素类型检查
        # 情况 A: 整数型毫秒时间戳
        if np.issubdtype(arr_check.dtype, np.integer):
            return np.all(arr_check > 10**11)  # 简单判定是否像毫秒级时间戳

        # 情况 B: datetime64[ms]
        if np.issubdtype(arr_check.dtype, np.datetime64):
            return arr_check.dtype == "datetime64[ms]"

        return False

    #
    #   返回相对于父浪，自身浪的名字
    #
    @property
    def child_label_wave_name(self) -> Optional[str]:
        if self.child_label is not None:
            return self.child_label.wave_name
        return None

    @property
    def wave_subdivision(self) -> Optional[DNextsEnumWaveSubdivision]:
        return get_dnexts_subwave_size_by_wave_type(wave_type=self.wave_type)
