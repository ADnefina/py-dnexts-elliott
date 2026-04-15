# End-To-End Tests

Put tests here when they run through real application entrypoints or near-production workflows, such as `run_analyzer()` with a real PostgreSQL-backed configuration.

Mark these tests with `@pytest.mark.e2e`. Add `@pytest.mark.db` when they require PostgreSQL.
