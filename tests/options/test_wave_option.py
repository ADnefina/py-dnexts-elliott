from options.wave_option import WaveOption
from options.wave_option_generator2 import WaveOptionGenerator2
from options.wave_option_generator3 import WaveOptionGenerator3
from options.wave_option_generator5 import WaveOptionGenerator5


def test_wave_option_generator2():
    wave_option_gen_2 = WaveOptionGenerator2(up_to=15)
    assert wave_option_gen_2.number > 0
    for option in wave_option_gen_2.sorted_options:
        assert type(option) is WaveOption
        wave_option_values = option.values
        assert type(wave_option_values) is list
        assert 2 == len(wave_option_values)
        for value in wave_option_values:
            assert type(value) is int
            assert value >= 0


def test_wave_option_generator2_hash():
    wave_option_gen_2 = WaveOptionGenerator2(up_to=15)
    assert wave_option_gen_2.number > 0
    for option in wave_option_gen_2.sorted_options:
        assert type(option) is WaveOption
        hash_val = hash(option)
        assert hash_val


def test_wave_option_generator3():
    wave_option_gen_3 = WaveOptionGenerator3(up_to=15)
    assert wave_option_gen_3.number > 0
    for option in wave_option_gen_3.sorted_options:
        assert type(option) is WaveOption
        wave_option_values = option.values
        assert type(wave_option_values) is list
        assert 3 == len(wave_option_values)
        for value in wave_option_values:
            assert type(value) is int
            assert value >= 0


def test_wave_option_generator5():
    wave_option_gen_5 = WaveOptionGenerator5(up_to=15)
    assert wave_option_gen_5.number > 0
    for option in wave_option_gen_5.sorted_options:
        assert type(option) is WaveOption
        wave_option_values = option.values
        assert type(wave_option_values) is list
        assert 5 == len(wave_option_values)
        for value in wave_option_values:
            assert type(value) is int
            assert value >= 0


def test_is_valid_values():

    assert WaveOption.is_valid_values(arr=[0, 0, 0, 0, 0])
    assert WaveOption.is_valid_values(arr=[0, 0, 0], expected_len=3)

    assert not WaveOption.is_valid_values(arr=[0, 0])
    assert not WaveOption.is_valid_values(arr=[0, 0, 0])
    assert not WaveOption.is_valid_values(arr=[0, 0, 0, 0])
    assert not WaveOption.is_valid_values(arr=[0, 0, 0, 0, 0, 0])
