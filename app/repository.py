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
    """
    查整张表并降序排列
    :param db_path:
    :return: [dict]
    """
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
    """按创建时间倒序查询拨测记录，已转为字典列表；无记录时返回空列表 []。"""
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


def get_alert_state(target_id: int, db_path: Path = DatabaseConfig.DB_PATH) -> dict | None:
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT *
            FROM alert_states
            WHERE target_id = ?
            """,
            (target_id,)
        ).fetchone()

        return dict(row) if row else None


def upsert_alert_state(target_id: int, status: str = "unknown", consecutive_failures: int = 0,
                       last_error: str | None = None, last_checked_at: str | None = None,
                       last_alerted_at: str | None = None, db_path: Path = DatabaseConfig.DB_PATH) -> dict:
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO alert_states
            (target_id, status, consecutive_failures, last_error, last_checked_at, last_alerted_at)
            VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (target_id) DO
            UPDATE SET
                status = excluded.status,
                consecutive_failures = excluded.consecutive_failures,
                last_error = excluded.last_error,
                last_checked_at = excluded.last_checked_at,
                last_alerted_at = excluded.last_alerted_at,
                updated_at = CURRENT_TIMESTAMP
            """,
            (target_id, status, consecutive_failures, last_error, last_checked_at, last_alerted_at)
        )

        row = conn.execute(
            """
            SELECT *
            FROM alert_states
            WHERE target_id = ?
            """,
            (target_id,)
        ).fetchone()

        return dict(row)


def get_target_stats(target_id: int, db_path: Path = DatabaseConfig.DB_PATH) -> dict:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM check_logs
            WHERE target_id = ?
            """,
            (target_id,)
        ).fetchall()

        total_checks = len(rows)
        success_checks = len([row for row in rows if row["is_success"] == 1])
        failed_checks = total_checks - success_checks
        success_rate = round(success_checks / total_checks * 100, 2) if total_checks > 0 else 0.0
        amount_latency_ms = [row["latency_ms"] for row in rows if row["latency_ms"] is not None]
        avg_latency_ms = round(sum(amount_latency_ms) / len(amount_latency_ms), 2) if amount_latency_ms else None

        return {"target_id": target_id, "total_checks": total_checks, "success_checks": success_checks,
                "failed_checks": failed_checks, "success_rate": success_rate, "avg_latency_ms": avg_latency_ms}
