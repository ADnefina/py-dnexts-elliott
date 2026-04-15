import pytest


INTEGRATION_TEST_DIR = "tests/integration/"


def pytest_collection_modifyitems(items):
    for item in items:
        if INTEGRATION_TEST_DIR in item.nodeid:
            item.add_marker(pytest.mark.integration)
            if "services/data" in item.nodeid:
                item.add_marker(pytest.mark.db)
