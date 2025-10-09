import pytest
import ray


@pytest.fixture(scope="session", autouse=True)
def ray_setup_and_teardown():
    """
    自动在测试会话开始时 init，在结束时 shutdown。
    """
    # 避免启动 dashboard 占资源
    ray.init(include_dashboard=False, ignore_reinit_error=True)
    yield
    ray.shutdown()
