import pytest
from pathlib import Path

from app.database import init_db
from app.repository import create_target, list_check_logs, get_alert_state
from app.services import run_check_for_target


@pytest.fixture
def database(tmp_path: Path):
    db_path = tmp_path / "test_db.db"
    init_db(db_path)
    return db_path


def test_normal_run(monkeypatch: pytest.MonkeyPatch, database: Path):
    fake_data = {"is_success": 1, "status_code": 200, "latency_ms": 5.0, "error_message": None}

    def fake_probe(*args, **kwargs):
        return fake_data

    monkeypatch.setattr("app.services.probe_target", fake_probe)
    created = create_target("Tom", "https://google.com", db_path=database)
    check_log = run_check_for_target(created["id"], db_path=database)
    list_check = list_check_logs(check_log["target_id"], db_path=database)

    assert check_log["target_id"] == created["id"]
    assert check_log["is_success"] == 1
    assert check_log["status_code"] == 200
    assert check_log["error_message"] == fake_data["error_message"]
    assert len(list_check) == 1


def test_not_exists_target_id(monkeypatch: pytest.MonkeyPatch, database: Path):
    def fake_probe(*args, **kwargs):
        raise AssertionError("不应该发起拨测")

    monkeypatch.setattr("app.services.probe_target", fake_probe)
    check_log = run_check_for_target(999, db_path=database)

    assert check_log is None


def test_first_probe_success(monkeypatch: pytest.MonkeyPatch, database: Path):
    fake_data = {"is_success": 1, "status_code": 200, "latency_ms": 5.0, "error_message": None}

    def fake_probe(*args, **kwargs):
        return fake_data

    monkeypatch.setattr("app.services.probe_target", fake_probe)
    created = create_target("Tom", "https://google.com", db_path=database)
    run_check_for_target(created["id"], db_path=database)
    res = get_alert_state(created["id"], db_path=database)

    assert res["status"] == "healthy"
    assert res["consecutive_failures"] == 0
    assert res["last_error"] is None
    assert res["last_checked_at"] is not None
    assert res["last_alerted_at"] is None


def test_alert_after_consecutive_failure_reach_threshold(monkeypatch: pytest.MonkeyPatch, database: Path):
    fake_data = {"is_success": 0, "status_code": 200, "latency_ms": 20.0, "error_message": "time out"}

    def fake_probe(*args, **kwargs):
        return fake_data

    monkeypatch.setattr("app.services.probe_target", fake_probe)
    created = create_target("Tom", "https://google.com", failure_threshold=2, db_path=database)
    run_check_for_target(created["id"], db_path=database)
    res_first = get_alert_state(created["id"], db_path=database)

    assert res_first["consecutive_failures"] == 1
    assert res_first["status"] == "unknown"
    assert res_first["last_error"] is not None
    assert res_first["last_alerted_at"] is None
    assert res_first["last_checked_at"] is not None

    run_check_for_target(created["id"], db_path=database)
    res_second = get_alert_state(created["id"], db_path=database)

    assert res_second["status"] == "alerting"
    assert res_second["consecutive_failures"] == 2
    assert res_second["last_alerted_at"] is not None


def test_self_heal_after_alerting(monkeypatch: pytest.MonkeyPatch, database: Path):
    fake_data = {"is_success": 0, "status_code": 200, "latency_ms": 25.0, "error_message": "time out"}

    def fake_probe(*args, **kwargs):
        return fake_data

    monkeypatch.setattr("app.services.probe_target", fake_probe)
    created = create_target("Tom", "https://google.com", failure_threshold=2, db_path=database)
    run_check_for_target(created["id"], db_path=database)
    run_check_for_target(created["id"], db_path=database)
    res_first = get_alert_state(created["id"], db_path=database)

    assert res_first["status"] == "alerting"
    assert res_first["last_alerted_at"] is not None

    fake_data = {"is_success": 1, "status_code": 200, "latency_ms": 5.0, "error_message": None}
    run_check_for_target(created["id"], db_path=database)
    res_second = get_alert_state(created["id"], db_path=database)

    assert res_second["status"] == "healthy"
    assert res_second["consecutive_failures"] == 0
    assert res_second["last_error"] is None
    assert res_second["last_alerted_at"] == res_first["last_alerted_at"]
