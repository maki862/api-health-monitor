import sqlite3
from pathlib import Path
import pytest

from app.database import init_db
from app.repository import create_target, get_target_by_id, list_targets, delete_target, create_check_log, \
    list_check_logs, get_alert_state, upsert_alert_state, get_target_stats


@pytest.fixture
def database(tmp_path: Path):
    test_db_path = tmp_path / "test_db.db"
    init_db(test_db_path)
    return test_db_path


def test_insert_select_normal(database: Path):
    created = create_target(name="Tom", url="https://google.com", db_path=database)

    selected = get_target_by_id(created["id"], db_path=database)

    assert selected == created
    assert created["name"] == "Tom"
    assert created["url"] == "https://google.com"
    assert created["method"] == "GET"


def test_select_not_exist(database: Path):
    selected = get_target_by_id(999, db_path=database)

    assert selected is None


def test_create_duplicate_target(database: Path):
    create_target(name="Tom", url="https://google.com", db_path=database)

    with pytest.raises(sqlite3.IntegrityError):
        create_target(name="Tom", url="https://google.com", db_path=database)


def test_empty_list(database: Path):
    result = list_targets(db_path=database)

    assert result == []


def test_list_targets_order(database: Path):
    create_target(name="Tom", url="https://google.com", db_path=database)
    create_target(name="Tim", url="https://wechat.com", db_path=database)
    result = list_targets(db_path=database)

    assert len(result) == 2
    assert result[0]["id"] < result[1]["id"]
    assert result[0]["name"] == "Tom"
    assert result[1]["name"] == "Tim"


def test_delete_normal(database: Path):
    created = create_target(name="Tom", url="https://google.com", db_path=database)
    deleted = delete_target(created["id"], db_path=database)
    selected = get_target_by_id(created["id"], db_path=database)

    assert deleted is True
    assert selected is None


def test_delete_not_exist(database: Path):
    deleted = delete_target(999, db_path=database)

    assert deleted is False


def test_create_and_select_by_desc(database: Path):
    created = create_target(name="Tom", url="https://google.com", db_path=database)
    create_check_log(created["id"], 1, db_path=database)
    create_check_log(created["id"], 0, db_path=database)

    selected = list_check_logs(created["id"], db_path=database)

    assert len(selected) == 2
    assert selected[0]["id"] > selected[1]["id"]
    assert selected[0]["is_success"] == 0


def test_limit_target_count(database: Path):
    limited = list_check_logs(1, db_path=database)

    assert limited == []

    created = create_target(name="Tom", url="https://google.com", db_path=database)
    create_check_log(created["id"], 1, db_path=database)
    create_check_log(created["id"], 0, db_path=database)
    create_check_log(created["id"], 1, db_path=database)
    selected = list_check_logs(created["id"], 2, db_path=database)

    assert len(selected) == 2
    assert selected[0]["id"] > selected[1]["id"]


def test_foreign_blocks_orphan_log(database: Path):
    with pytest.raises(sqlite3.IntegrityError):
        create_check_log(999, 0, db_path=database)


def test_get_alert_states(database: Path):
    res = get_alert_state(999, db_path=database)
    result = create_target(name="Tom", url="https://google.com", db_path=database)
    upsert_alert_state(result["id"], status="healthy", consecutive_failures=0, db_path=database)
    fetched = get_alert_state(result["id"], db_path=database)

    assert res is None
    assert fetched["status"] == "healthy"
    assert fetched["target_id"] == result["id"]


def test_upsert_alert_state(database: Path):
    res = create_target(name="Tom", url="https://google.com", db_path=database)
    res_one = upsert_alert_state(res["id"], status="healthy", consecutive_failures=0, db_path=database)
    res_two = upsert_alert_state(res["id"], status="alerting", consecutive_failures=3, last_error="timeout",
                                 db_path=database)

    assert res_two["status"] == "alerting"
    assert res_two["consecutive_failures"] == 3
    assert res_two["last_error"] == "timeout"


def test_foreign_blocks_orphan_alert_state(database: Path):
    with pytest.raises(sqlite3.IntegrityError):
        upsert_alert_state(999, status="unknown", db_path=database)

    res = create_target(name="Tom", url="https://google.com", db_path=database)
    with pytest.raises(sqlite3.IntegrityError):
        upsert_alert_state(res["id"], status="error", db_path=database)


def test_get_target_stats_ignores_none_latency(database: Path):
    res_created = create_target(name="Tom", url="https://google.com", db_path=database)
    create_check_log(res_created["id"], 0, latency_ms=10.0, db_path=database)
    create_check_log(res_created["id"], 1, latency_ms=20.0, db_path=database)
    create_check_log(res_created["id"], 1, db_path=database)
    res = get_target_stats(res_created["id"], db_path=database)

    assert res["avg_latency_ms"] == 15.0
