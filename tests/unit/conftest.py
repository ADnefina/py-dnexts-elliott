import pytest


UNIT_TEST_DIR = "tests/unit/"


def pytest_collection_modifyitems(items):
    for item in items:
        if UNIT_TEST_DIR in item.nodeid:
            item.add_marker(pytest.mark.unit)
