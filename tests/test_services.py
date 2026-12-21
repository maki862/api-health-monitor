import pytest
from pathlib import Path

from app.database import init_db
from app.repository import create_target, list_check_logs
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
