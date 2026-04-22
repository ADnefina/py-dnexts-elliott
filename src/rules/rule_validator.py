from typing import Optional, Tuple
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumSubwaveLabel
from models.elliott_wave import ElliottWave, is_valid_elliott_wave
from models.job_payload import JobPayload
from dnextsutils.utils import DNextsSysUtil
from waves.mono_wave import MonoWave
from rules.wave_rule import WaveRule
from waves.mono_wave_up import MonoWaveUp
from waves.mono_wave_down import MonoWaveDown
from dnextsutils.utils import DNextsLogUtil
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import payload_context, prefix_embedded_timestamp_range, wave_context


#
#   Class to build a wave pattern from consecutive MonoWaves, e.g. 5 for an impulse and 3 for a correction
#
class RuleValidator:

    def __init__(
        self,
        elliott_wave: ElliottWave,
        job_payload: JobPayload,
    ):
        if not is_valid_elliott_wave(elliott_wave):
            raise ValueError(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid elliott_wave")
        if 0 == len(elliott_wave.subwaves):
            raise ValueError(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: invalid elliott_wave.subwaves")

        #
        self.elliott_wave = elliott_wave
        self.job_payload = job_payload

        #   wave array
        self.wave_array = elliott_wave.subwaves
        self.degree = elliott_wave.subwaves[0].degree
        self.type = str  # impulse, correction, zigzag etc

        #
        #   dict.setdefault(key, default) 是 Python 字典的一个方法，功能如下：
        #   如果 key 已经存在于字典中，那么返回这个 key 对应的值，不做任何修改。
        #   如果 key 不存在，就把 key 添加到字典中，并赋值为 default，然后返回这个默认值。
        #   换句话说，它既获取某个 key 的值，又可以在 key 不存在时设定默认值。
        #
        tmp = dict()
        for i, wave in enumerate(self.wave_array):
            #
            #   TODO
            #   if len waves = 3 -> map 1 - a etc
            #   没太理解这个 todo
            #
            key = f"wave{i+1}"
            tmp.setdefault(key, wave)

        #   wave dict
        self.wave_dict = tmp

    #
    #   Checks if WaveRule is valid for the RuleValidator
    #
    #   :param waverule:
    #   :return: True if all WaveRules are fullfilled, False otherwise
    #
    def check_rule(self, wave_rule: WaveRule) -> Tuple[Optional[str], bool]:
        """
        验证所有规则

        Return
            err         - str
            valid_rules - bool
        """
        if not isinstance(wave_rule, WaveRule):
            return "invalid wave_rule", False
        #
        violated_keys = []
        for key in wave_rule.conditions:
            if not self.check_rule_by_key(wave_rule=wave_rule, rule_key=key):
                violated_keys.append(key)

        if len(violated_keys) > 0:
            wave_rule_name = wave_rule.name
            violated_keys = ",".join(violated_keys)
            return (
                f"wave_rule_name={ wave_rule_name }, violated_keys={ violated_keys }, pivot_timestamps={ self.elliott_wave.get_pivot_timestamps() }",
                False,
            )
        #
        return None, True

    def check_rule_by_key(self, wave_rule: WaveRule, rule_key: str) -> bool:
        """
        根据 key 来验证规则
        """
        __method_name = f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() }"
        if not isinstance(wave_rule, WaveRule):
            return False
        if not isinstance(rule_key, str) or not rule_key.strip():
            return False

        #
        rule_dict = wave_rule.conditions.get(rule_key, None)
        if not rule_dict:
            return False

        #
        #   ruleKey         : 'w2_1'
        #   conditionDict   : { 'waves' : ["wave1", "wave2"], 'function' : lambda waveA, waveB: waveA.high > waveB.high, 'message' : '' }
        #
        enabled = rule_dict.get("enabled", True)
        if not enabled:
            #   不启用该规则，直接返回 True
            return True

        rule_subwave_names = self.__correct_wave_names(rule_dict.get("waves"))
        rule_subwave_count = len(rule_subwave_names)
        rule_function = None
        rule_message = None
        if DNextsEnumMarketTrend.UPTREND == self.job_payload.market_trend:
            #   优先取 up 的规则 function 与 message
            rule_function = rule_dict.get("function_up")
            rule_message = rule_dict.get("message_up")
        elif DNextsEnumMarketTrend.DOWNTREND == self.job_payload.market_trend:
            #   优先取 down 的规则 function 与 message
            rule_function = rule_dict.get("function_down")
            rule_message = rule_dict.get("message_down")
        #
        if rule_function is None:
            rule_function = rule_dict.get("function")
        if rule_message is None:
            rule_message = rule_dict.get("message")

        if rule_function is None:
            raise ValueError(f"{ __method_name } :: invalid rule_function, { rule_function }")
        if rule_message is None:
            raise ValueError(f"{ __method_name } :: invalid rule_message, { rule_message }")

        #
        common_debug_info = (
            f"market_trend={ self.elliott_wave.market_trend }, wave_type={ self.elliott_wave.wave_type }, timeframe={ self.elliott_wave.timeframe }, "
            f"wave_timestamp_start={ self.elliott_wave.wave_timestamp_start }, wave_timestamp_end={ self.elliott_wave.wave_timestamp_end }"
        )

        #   2波段
        if 2 == rule_subwave_count:
            wave0 = self.wave_dict.get(rule_subwave_names[0])
            wave1 = self.wave_dict.get(rule_subwave_names[1])
            if not rule_function(wave0, wave1):
                self.__emit_rule_fail(wave_rule=wave_rule, rule_key=rule_key, rule_message=rule_message)
                DNextsLogUtil.info(
                    prefix_embedded_timestamp_range(
                        f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: "
                        f"rule violation : {wave_rule.name} > {rule_key} : {rule_message} | { common_debug_info }, "
                        f"pivot_timestamps={ self.elliott_wave.get_pivot_timestamps() }"
                    )
                )
                return False

        #   3波段
        elif 3 == rule_subwave_count:
            wave0 = self.wave_dict.get(rule_subwave_names[0])
            wave1 = self.wave_dict.get(rule_subwave_names[1])
            wave2 = self.wave_dict.get(rule_subwave_names[2])
            if not rule_function(wave0, wave1, wave2):
                self.__emit_rule_fail(wave_rule=wave_rule, rule_key=rule_key, rule_message=rule_message)
                DNextsLogUtil.info(
                    prefix_embedded_timestamp_range(
                        f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: "
                        f"rule violation : {wave_rule.name} > {rule_key} : {rule_message} | { common_debug_info }, "
                        f"pivot_timestamps={ self.elliott_wave.get_pivot_timestamps() }"
                    )
                )
                return False

        #   4波段
        elif 4 == rule_subwave_count:
            wave0 = self.wave_dict.get(rule_subwave_names[0])
            wave1 = self.wave_dict.get(rule_subwave_names[1])
            wave2 = self.wave_dict.get(rule_subwave_names[2])
            wave3 = self.wave_dict.get(rule_subwave_names[3])
            if not rule_function(wave0, wave1, wave2, wave3):
                self.__emit_rule_fail(wave_rule=wave_rule, rule_key=rule_key, rule_message=rule_message)
                DNextsLogUtil.info(
                    prefix_embedded_timestamp_range(
                        f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: "
                        f"rule violation : {wave_rule.name} > {rule_key} : {rule_message} | { common_debug_info }, "
                        f"pivot_timestamps={ self.elliott_wave.get_pivot_timestamps() }"
                    )
                )
                return False

        #   5波段
        elif 5 == rule_subwave_count:
            wave0 = self.wave_dict.get(rule_subwave_names[0])
            wave1 = self.wave_dict.get(rule_subwave_names[1])
            wave2 = self.wave_dict.get(rule_subwave_names[2])
            wave3 = self.wave_dict.get(rule_subwave_names[3])
            wave4 = self.wave_dict.get(rule_subwave_names[4])
            if not rule_function(wave0, wave1, wave2, wave3, wave4):
                self.__emit_rule_fail(wave_rule=wave_rule, rule_key=rule_key, rule_message=rule_message)
                DNextsLogUtil.info(
                    prefix_embedded_timestamp_range(
                        f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: "
                        f"rule violation : {wave_rule.name} > {rule_key} : {rule_message} | { common_debug_info }, "
                        f"pivot_timestamps={ self.elliott_wave.get_pivot_timestamps() }"
                    )
                )
                return False

        #   其他未实现
        else:
            raise NotImplementedError(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: only checking for 2 to 5 sub-waves is supported; other counts are not implemented  | { common_debug_info }"
            )

        #
        return True

    def __emit_rule_fail(self, wave_rule: WaveRule, rule_key: str, rule_message: str) -> None:
        context = payload_context(
            self.job_payload,
            rule_name=wave_rule.name,
            rule_key=rule_key,
            message=rule_message,
        )
        context.update(wave_context(self.elliott_wave))
        AnalysisEventLogger.emit("RULE_FAIL", context, level="DEBUG")

    @property
    def low(self) -> float:
        return self.wave_array[0].low

    @property
    def high(self) -> float:
        return self.wave_array[-1].high

    @property
    def idx_start(self) -> int:
        return self.wave_dict.get("wave1").idx_start

    @property
    def idx_end(self) -> int:
        if "wave5" in self.wave_dict.keys():
            return self.wave_dict.get("wave5").idx_end
        else:
            return self.wave_dict.get("wave3").idx_end

    @property
    def start_end_timestamps(self):
        timestamps = list()
        for __wave_no, wave in self.wave_dict.items():
            timestamps.extend(wave.start_end_timestamps)
        return timestamps

    @property
    def values(self):
        values = list()
        for __wave_no, wave in self.wave_dict.items():
            if isinstance(wave, MonoWaveUp):
                values.extend([wave.low, wave.high])
            elif isinstance(wave, MonoWaveDown):
                values.extend([wave.high, wave.low])
            else:
                raise NotImplementedError()

        return values

    #
    #   Labels 12345 for impulse and ABC for correction to be placed at the end of the waves in the plots.
    #
    @property
    def labels(self) -> list:
        labels = list()
        #   取第一个 wave 对象的 length 作为基准长度
        reference_length = next(iter(self.wave_dict.items()))[1].length
        wave: MonoWave
        for wave_no, wave in self.wave_dict.items():
            if wave.label in [
                DNextsEnumSubwaveLabel.WAVEB,
                DNextsEnumSubwaveLabel.WAVE2,
                DNextsEnumSubwaveLabel.WAVE3,
            ]:
                #   wave.length/reference_length 当前波段长度与基准波段长度的比例
                labels.extend([" ", f"{ wave.label.wave_name } ({round( wave.length / reference_length, 3)})"])
            else:
                labels.extend([" ", f"{ wave.label.wave_name }"])
        return labels

    #
    #   等于
    #
    def __eq__(self, other):
        if all(
            [
                self.wave_dict[key].low == other.wave_dict[key].low and self.wave_dict[key].high == other.wave_dict[key].high
                for key, value in self.wave_dict.items()
            ]
        ):
            return True
        else:
            return False

    #
    #   哈希
    #
    def __hash__(self):
        hash_str = f"{self.low}{self.high}"
        return hash(hash_str)

    #
    #   矫正 wave 名称
    #
    @staticmethod
    def __correct_wave_names(wave_names):
        """
        矫正 wave 名称，按规则将指定的名称替换为对应的标准名称。

        参数:
            wave_names (list): 包含原始 wave 名称的列表。

        返回:
            list: 矫正后的 wave 名称列表。

        示例：
        waveNames = [
            "wave1", "wave2", "wave3", "wave4", "wave5",
            "waveA", "waveB", "waveC", "waveD", "waveE",
            "waveW", "waveX", "waveY", "waveXX", "waveZ"
        ]
        输出：
        ['wave1', 'wave2', 'wave3', 'wave4', 'wave5',
        'wave1', 'wave2', 'wave3', 'wave4', 'wave5',
        'wave1', 'wave2', 'wave3', 'wave4', 'wave5']
        """
        replacement_map = {
            "waveA": "wave1",
            "waveB": "wave2",
            "waveC": "wave3",
            "waveD": "wave4",
            "waveE": "wave5",
            "waveW": "wave1",
            "waveX": "wave2",
            "waveY": "wave3",
            "waveXX": "wave4",
            "waveZ": "wave5",
        }
        return [replacement_map.get(name, name) for name in wave_names]
