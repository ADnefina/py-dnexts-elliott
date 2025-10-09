from rules.rule_validator import RuleValidator


#
#   One Cycle of 12345 -> ABC
#
class WaveCycle:

    def __init__(self, wavepattern_up: RuleValidator, wavepattern_down: RuleValidator):
        self.wp_up = wavepattern_up
        self.wp_down = wavepattern_down
        self.degree = self.wp_up.degree
        self.waves = list()
        self.extract_waves()

    @property
    def end_idx(self):
        return self.wp_down.end_idx

    @property
    def start_idx(self):
        return self.wp_up.start_idx

    def extract_waves(self):
        for key, wave in self.wp_up.wave_dict.items():
            self.waves.append(wave)

        for key, wave in self.wp_down.wave_dict.items():
            self.waves.append(wave)

    # @property
    # def dates(self):
    #     dates = self.wp_up.start_end_dates
    #     dates.extend(self.wp_down.start_end_dates)
    #     return dates

    @property
    def values(self):
        values = self.wp_up.values
        values.extend(self.wp_down.values)
        return values

    @property
    def labels(self):
        labels = self.wp_up.labels
        labels.extend(self.wp_down.labels)
        return labels

    # @classmethod
    # def from_wave_options(cls, df: pd.DataFrame, waveoptions_up: WaveOption, waveoptions_down: WaveOption):
    #     idx_start = np.argmin(np.array(list(df['low'])))
    #
    #     wa = WaveAnalyzer(df=df)
    #
    #     waves_up = wa.find_impulsive_wave(idx_start=idx_start, wave_config=waveoptions_up.values)
    #     wave_pattern_up = RuleValidator(waves_up)
    #     waves_down = wa.find_corrective_wave(idx_start=waves_up[4].idx_end, wave_config=waveoptions_down.values)
    #     wave_pattern_down = RuleValidator(waves_down)
    #
    #     return cls(wave_pattern_up, wave_pattern_down)

    def __eq__(self, other):
        if self.wp_down.values == other.wp_down.values and self.wp_up.values == other.wp_up.values:
            return True
        else:
            return False

    def __hash__(self):
        str_to_hash = f"{self.wp_up.values}_{self.wp_down.values}"
        return hash(str_to_hash)
