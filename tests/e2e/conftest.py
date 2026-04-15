import pytest


E2E_TEST_DIR = "tests/e2e/"


def pytest_collection_modifyitems(items):
    for item in items:
        if E2E_TEST_DIR in item.nodeid:
            item.add_marker(pytest.mark.e2e)
