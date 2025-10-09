import pytest
from enums.enum_subwave_label import EnumSubwaveLabel, get_subwave_label


def test_wave_name():
    assert isinstance(EnumSubwaveLabel.WAVE1, EnumSubwaveLabel)
    assert isinstance(EnumSubwaveLabel.WAVE1, str)

    assert EnumSubwaveLabel.WAVE1.wave_name == "Wave1"
    assert EnumSubwaveLabel.WAVE2.wave_name == "Wave2"
    assert EnumSubwaveLabel.WAVEA.wave_name == "WaveA"
    assert EnumSubwaveLabel.WAVEX.wave_name == "WaveX"

    assert EnumSubwaveLabel("X").wave_name == "WaveX"

    with pytest.raises(ValueError, match=".*is not a valid EnumSubwaveLabel"):
        EnumSubwaveLabel("M").wave_name == "WaveM"


def test_get_subwave_label():
    # 测试合法输入

    # test_abc_wave
    assert get_subwave_label(1, is_wxyxxz=False) == "A"
    assert get_subwave_label(2, is_wxyxxz=False) == "B"
    assert get_subwave_label(3, is_wxyxxz=False) == "C"
    assert get_subwave_label(4, is_wxyxxz=False) == "D"
    assert get_subwave_label(5, is_wxyxxz=False) == "E"

    # test_wxy_wave_true
    assert get_subwave_label(1, is_wxyxxz=True) == "W"
    assert get_subwave_label(2, is_wxyxxz=True) == "X"
    assert get_subwave_label(3, is_wxyxxz=True) == "Y"
    assert get_subwave_label(4, is_wxyxxz=True) == "XX"
    assert get_subwave_label(5, is_wxyxxz=True) == "Z"

    # test_wxyxxz_wave_None
    assert get_subwave_label(1, is_wxyxxz=None) == "1"
    assert get_subwave_label(2, is_wxyxxz=None) == "2"
    assert get_subwave_label(3, is_wxyxxz=None) == "3"
    assert get_subwave_label(4, is_wxyxxz=None) == "4"
    assert get_subwave_label(5, is_wxyxxz=None) == "5"

    # 测试默认值
    # test_default
    assert get_subwave_label(1) == "1"
    assert get_subwave_label(2) == "2"
    assert get_subwave_label(3) == "3"
    assert get_subwave_label(4) == "4"
    assert get_subwave_label(5) == "5"

    # 测试 number 越界
    # test_invalid_number
    # test_wxyxxz_index_out_of_range
    with pytest.raises(ValueError, match=".*num must be one of 1, 2, 3, 4, 5"):  # 已在 number 检查捕获
        get_subwave_label(0)
    with pytest.raises(ValueError, match=".*num must be one of 1, 2, 3, 4, 5"):
        get_subwave_label(0, is_wxyxxz=False)
    with pytest.raises(ValueError, match=".*num must be one of 1, 2, 3, 4, 5"):
        get_subwave_label(0, is_wxyxxz=True)

    with pytest.raises(ValueError, match=".*num must be one of 1, 2, 3, 4, 5"):
        get_subwave_label(6, is_wxyxxz=None)
    with pytest.raises(ValueError, match=".*num must be one of 1, 2, 3, 4, 5"):
        get_subwave_label(6, is_wxyxxz=False)
    with pytest.raises(ValueError, match=".*num must be one of 1, 2, 3, 4, 5"):
        get_subwave_label(6, is_wxyxxz=True)
