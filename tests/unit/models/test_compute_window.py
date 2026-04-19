import pytest

from models.compute_window import ComputeWindow


def test_compute_window_as_dict():
    compute_window = ComputeWindow(min=15, fast=128, normal=256, deep=512)

    assert compute_window.as_dict() == {
        "min": 15,
        "fast": 128,
        "normal": 256,
        "deep": 512,
    }


def test_compute_window_iter_until_uses_progressive_levels():
    compute_window = ComputeWindow(min=15, fast=128, normal=256, deep=512)

    assert list(compute_window.iter_until("fast")) == [("fast", 128)]
    assert list(compute_window.iter_until("normal")) == [("fast", 128), ("normal", 256)]
    assert list(compute_window.iter_until("deep")) == [
        ("fast", 128),
        ("normal", 256),
        ("deep", 512),
    ]


def test_compute_window_iter_until_defaults_empty_level_to_normal():
    compute_window = ComputeWindow(min=15, fast=128, normal=256, deep=512)

    assert list(compute_window.iter_until("")) == [("fast", 128), ("normal", 256)]
    assert list(compute_window.iter_until(None)) == [("fast", 128), ("normal", 256)]


def test_compute_window_max_for_level_normalizes_level():
    compute_window = ComputeWindow(min=15, fast=128, normal=256, deep=512)

    assert compute_window.max_for_level(" FAST ") == 128
    assert compute_window.max_for_level("Normal") == 256
    assert compute_window.max_for_level("DEEP") == 512


@pytest.mark.parametrize(
    "kwargs, match",
    [
        ({"min": 0, "fast": 128, "normal": 256, "deep": 512}, "invalid min"),
        ({"min": 15, "fast": 14, "normal": 256, "deep": 512}, "invalid fast"),
        ({"min": 15, "fast": 128, "normal": 127, "deep": 512}, "invalid normal"),
        ({"min": 15, "fast": 128, "normal": 256, "deep": 255}, "invalid deep"),
    ],
)
def test_compute_window_rejects_invalid_ordering(kwargs, match):
    with pytest.raises(ValueError, match=match):
        ComputeWindow(**kwargs)


def test_compute_window_rejects_unknown_level():
    compute_window = ComputeWindow(min=15, fast=128, normal=256, deep=512)

    with pytest.raises(ValueError, match="expected fast/normal/deep"):
        list(compute_window.iter_until("fixed"))

    with pytest.raises(ValueError, match="expected fast/normal/deep"):
        compute_window.max_for_level("fixed")
