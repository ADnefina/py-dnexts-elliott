from rules.wave_rule import WaveRule


#
#   调整浪（Corrective Wave）：反趋势方向的三浪结构（A-B-C）
#
#   Rules for a uptrend corrective wave according to
#   https://www.goldseiten-forum.com/attachment/113839-elliottwellentutorial-pdf/
#
class CorrectionRule(WaveRule):

    #
    #   构造函数
    #   暂时没有用到这个规则
    #
    def __init__(self):
        super().__init__("correction")

    #
    #   设置条件
    #
    def set_conditions(self) -> dict:
        conditions = {  # WAVE B
            "w2_1": {
                "waves": ["wave1", "wave2"],
                "function": lambda waveA, waveB: waveA.high > waveB.high,
                "message": "End of WaveB is higher than Start of WaveA.",
            },
            "w2_2": {
                "waves": ["wave1", "wave3"],
                "function": lambda waveA, waveC: waveA.low > waveC.low,
                "message": "End of WaveB is higher than Start of WaveA.",
            },
            "w2_3": {
                "waves": ["wave1", "wave2"],
                "function": lambda waveA, waveB: waveA.length > waveB.length,
                "message": "WaveB longer than WaveA.",
            },
            "w2_4": {
                "waves": ["wave1", "wave2"],
                "function": lambda waveA, waveB: waveB.duration < 10.0 * waveA.duration,
                "message": "WaveB longer (time wise) than 10 x WaveA.",
            },
            "w2_5": {
                "waves": ["wave1", "wave3"],
                "function": lambda waveA, waveC: waveC.length > 0.6 * waveA.length,
                "message": "WaveC shorter (value wise) than 0.60 x WaveA.",
            },
            "w2_6": {
                "waves": ["wave1", "wave3"],
                "function": lambda waveA, waveC: waveC.length < 2.61 * waveA.length,
                "message": "WaveB longer (value wise) than 2.61 x WaveA.",
            },
            "w2_7": {
                "waves": ["wave1", "wave2"],
                "function": lambda waveA, waveB: waveB.length < 0.618 * waveA.length,
                "message": "WaveB longer (value wise) than 0.618 x WaveA.",
            },
            "w3_1": {
                "waves": ["wave1", "wave3"],
                "function": lambda waveA, waveC: waveC.duration < 10.0 * waveA.duration,
                "message": "WaveB longer (value wise) than 2.61 x WaveA.",
            },
            "w3_2": {
                "waves": ["wave1", "wave2"],
                "function": lambda waveA, waveB: waveB.length > 0.35 * waveA.length,
                "message": "WaveB shorter (value wise) than 0.35 x WaveA.",
            },
        }
        return conditions
