from pathlib import Path
import sqlite3
import pytest

from app.database import db_session, init_db


@pytest.fixture
def database(tmp_path: Path):
    test_db_path = tmp_path / "test_db.db"
    init_db(test_db_path)
    return test_db_path


def test_init_db_create_table(database: Path):
    init_db(database)
    with db_session(database) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type = 'table'")

        rows = cursor.fetchall()
        tables = [row["name"] for row in rows]

        assert "targets" in tables
        assert "check_logs" in tables
        assert "alert_states" in tables

        cursor.execute("SELECT name FROM sqlite_master WHERE type = 'index'")

        rows = cursor.fetchall()
        indexes = [row["name"] for row in rows]

        assert "idx_logs_target_time" in indexes

def test_foreign_key_blocks_orphan_log(database):
    with pytest.raises(sqlite3.IntegrityError):
        with db_session(database) as conn:
            faker_data = (999, 0)
            conn.execute(
                """
                INSERT INTO check_logs (target_id, is_success)
                VALUES (?, ?)
                """,
                faker_data
            )
