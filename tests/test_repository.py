import sqlite3
from pathlib import Path
import pytest

from app.database import init_db
from app.repository import create_target, get_target_by_id, list_targets, delete_target, create_check_log, \
    list_check_logs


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
    limited = list_check_logs(1,db_path=database)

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
