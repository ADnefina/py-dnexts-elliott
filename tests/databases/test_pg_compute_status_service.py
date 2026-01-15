from enums.controls.enum_compute_status import EnumComputeStatus
from services.data.pg_compute_status_service import PgComputeStatusService


pg_compute_status_service = PgComputeStatusService()


def test_get_state():
    pg_compute_status_service.clear_all()

    compute_status1 = pg_compute_status_service.get_state()
    assert compute_status1
    assert compute_status1.id > 0

    compute_status2 = pg_compute_status_service.get_state()
    assert compute_status2
    assert compute_status2.id > 0
    assert compute_status1.id == compute_status2.id


def test_mark_started():
    pg_compute_status_service.clear_all()

    marked = pg_compute_status_service.mark_started()
    assert marked is False

    compute_status1 = pg_compute_status_service.get_state()
    assert compute_status1
    assert compute_status1.id > 0

    marked = pg_compute_status_service.mark_finished()
    assert marked is True

    marked = pg_compute_status_service.mark_started()
    assert marked is True

    compute_status2 = pg_compute_status_service.get_state()
    assert compute_status2
    assert compute_status2.id > 0
    assert compute_status2.status == EnumComputeStatus.running


def test_mark_finished():
    pg_compute_status_service.clear_all()

    marked = pg_compute_status_service.mark_finished()
    assert marked is False

    compute_status1 = pg_compute_status_service.get_state()
    assert compute_status1
    assert compute_status1.id > 0

    marked = pg_compute_status_service.mark_started()
    assert marked is True

    marked = pg_compute_status_service.mark_finished()
    assert marked is True

    compute_status2 = pg_compute_status_service.get_state()
    assert compute_status2
    assert compute_status2.id > 0
    assert compute_status2.status == EnumComputeStatus.idle


def test_reset():
    pg_compute_status_service.clear_all()

    marked = pg_compute_status_service.mark_started()
    assert marked is False

    compute_status1 = pg_compute_status_service.get_state()
    assert compute_status1
    assert compute_status1.id > 0

    marked = pg_compute_status_service.mark_started()
    assert marked is True

    marked = pg_compute_status_service.reset()
    assert marked is True

    compute_status2 = pg_compute_status_service.get_state()
    assert compute_status2
    assert compute_status2.id > 0
    assert compute_status2.status == EnumComputeStatus.idle


if __name__ == "__main__":
    test_mark_started()
