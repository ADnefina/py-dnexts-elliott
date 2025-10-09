from utils.convert_util import ConvertUtil


def test_short_id():
    value = 1234567890
    # 二进制
    binary = ConvertUtil.short_id(value, 2)
    assert "1001001100101100000001011010010" == binary

    octal = ConvertUtil.short_id(value, 8)
    assert "11145401322" == octal

    decimal = ConvertUtil.short_id(value, 10)
    assert "1234567890" == decimal

    hexadecimal = ConvertUtil.short_id(value, 16)
    assert "499602d2" == hexadecimal

    base36 = ConvertUtil.short_id(value, 36)
    assert "kf12oi" == base36

    base62 = ConvertUtil.short_id(value, 62)
    assert "1ly7vk" == base62
