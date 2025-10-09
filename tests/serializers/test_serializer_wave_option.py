from options.wave_option import WaveOption
from options.wave_option_generator2 import WaveOptionGenerator2
from options.wave_option_generator3 import WaveOptionGenerator3
from options.wave_option_generator5 import WaveOptionGenerator5


def test_serialize_dict_2():
    wave_option_gen = WaveOptionGenerator2(up_to=15)
    for option_org in wave_option_gen.sorted_options:
        #   serialize
        json = option_org.to_dict()
        assert isinstance(json, dict)

        #   unserialize
        option_unserialized = WaveOption.from_dict(json)
        assert option_unserialized

        #   compare
        assert option_org == option_unserialized


def test_serialize__dict_3():
    wave_option_gen = WaveOptionGenerator3(up_to=15)
    for option_org in wave_option_gen.sorted_options:
        #   serialize
        json = option_org.to_dict()
        assert isinstance(json, dict)

        #   unserialize
        option_unserialized = WaveOption.from_dict(json)
        assert option_unserialized

        #   compare
        assert option_org == option_unserialized


def test_serialize_dict_5():
    wave_option_gen = WaveOptionGenerator5(up_to=15)
    for option_org in wave_option_gen.sorted_options:
        #   serialize
        json = option_org.to_dict()
        assert isinstance(json, dict)

        #   unserialize
        option_unserialized = WaveOption.from_dict(json)
        assert option_unserialized

        #   compare
        assert option_org == option_unserialized


############################################################
#   JSON
############################################################


def test_serialize_json_2():
    wave_option_gen = WaveOptionGenerator2(up_to=15)
    for option_org in wave_option_gen.sorted_options:
        #   serialize
        json = option_org.to_json()
        assert isinstance(json, str)

        #   unserialize
        option_unserialized = WaveOption.from_json(json)
        assert option_unserialized

        #   compare
        assert option_org == option_unserialized


def test_serialize_json_3():
    wave_option_gen = WaveOptionGenerator3(up_to=15)
    for option_org in wave_option_gen.sorted_options:
        #   serialize
        json = option_org.to_json()
        assert isinstance(json, str)

        #   unserialize
        option_unserialized = WaveOption.from_json(json)
        assert option_unserialized

        #   compare
        assert option_org == option_unserialized


def test_serialize_json_5():
    wave_option_gen = WaveOptionGenerator5(up_to=15)
    for option_org in wave_option_gen.sorted_options:
        #   serialize
        json = option_org.to_json()
        assert isinstance(json, str)

        #   unserialize
        option_unserialized = WaveOption.from_json(json)
        assert option_unserialized

        #   compare
        assert option_org == option_unserialized
