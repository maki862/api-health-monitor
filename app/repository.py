from pathlib import Path

from app.config import DatabaseConfig
from app.database import db_session


def create_target(name: str, url: str, method: str = "GET", timeout_seconds: float = 5.0, expected_status: int = 200,
                  expected_keyword: str | None = None, failure_threshold: int = 3, is_active: int = 1,
                  db_path: Path = DatabaseConfig.DB_PATH) -> dict:
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO targets
            (name, url, method, timeout_seconds, expected_status, expected_keyword, failure_threshold, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (name, url, method, timeout_seconds, expected_status, expected_keyword, failure_threshold, is_active)
        )
        row = conn.execute(
            """
            SELECT *
            FROM targets
            WHERE id = ?
            """,
            (cur.lastrowid,)
        ).fetchone()

        return dict(row)


def get_target_by_id(target_id: int, db_path: Path = DatabaseConfig.DB_PATH) -> dict | None:
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT *
            FROM targets
            WHERE id = ?
            """,
            (target_id,)
        ).fetchone()

        return dict(row) if row else None


def list_targets(db_path: Path = DatabaseConfig.DB_PATH) -> list[dict]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM targets
            ORDER BY id ASC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def delete_target(target_id: int, db_path: Path = DatabaseConfig.DB_PATH) -> bool:
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            DELETE
            FROM targets
            WHERE id = ?
            """,
            (target_id,)
        )

        return cur.rowcount > 0


def create_check_log(target_id: int, is_success: int, status_code: int | None = None, latency_ms: float | None = None,
                     error_message: str | None = None, db_path: Path = DatabaseConfig.DB_PATH) -> dict:
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO check_logs
                (target_id, is_success, status_code, latency_ms, error_message)
            VALUES (?, ?, ?, ?, ?)
            """,
            (target_id, is_success, status_code, latency_ms, error_message)
        )
        row = conn.execute(
            """
            SELECT *
            FROM check_logs
            WHERE id = ?
            """,
            (cur.lastrowid,)
        ).fetchone()

        return dict(row)


def list_check_logs(target_id: int, limit: int = 20, db_path: Path = DatabaseConfig.DB_PATH) -> list[dict]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM check_logs
            WHERE target_id = ?
            ORDER BY id DESC LIMIT ?
            """,
            (target_id, limit)
        ).fetchall()

        return [dict(row) for row in rows]
