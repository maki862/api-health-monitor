import sqlite3
from pathlib import Path
from contextlib import contextmanager

from app.config import DatabaseConfig


def get_connection(db_path: Path = DatabaseConfig.DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def db_session(db_path: Path = DatabaseConfig.DB_PATH):
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

# 建表
def init_db(db_path: Path = DatabaseConfig.DB_PATH) -> None:
    with db_session(Path(db_path)) as conn:
        schema = """
            CREATE TABLE IF NOT EXISTS targets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            method TEXT NOT NULL DEFAULT 'GET' CHECK (method IN ('GET', 'POST', 'HEAD')),
            timeout_seconds FLOAT NOT NULL DEFAULT 5.0 CHECK (timeout_seconds > 0),
            expected_status INTEGER NOT NULL DEFAULT 200 CHECK (expected_status BETWEEN 100 AND 599),
            expected_keyword TEXT,
            failure_threshold INTEGER NOT NULL DEFAULT 3 CHECK (failure_threshold >= 1), 
            is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (url, method)
            );
            CREATE TABLE IF NOT EXISTS check_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_id INTEGER NOT NULL,
            is_success INTEGER NOT NULL CHECK (is_success IN (0, 1)),
            status_code INTEGER,
            latency_ms FLOAT,
            error_message TEXT,
            checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, 
            FOREIGN KEY (target_id) REFERENCES targets(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_logs_target_time 
            ON check_logs (target_id, checked_at DESC);
            CREATE TABLE IF NOT EXISTS alert_states (
            target_id INTEGER PRIMARY KEY,
            status TEXT NOT NULL DEFAULT 'unknown' CHECK (status IN ('unknown', 'healthy', 'alerting')),
            consecutive_failures INTEGER NOT NULL DEFAULT 0 CHECK (consecutive_failures >= 0),
            last_error TEXT,
            last_checked_at TEXT,
            last_alerted_at TEXT,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, 
            FOREIGN KEY (target_id) REFERENCES targets(id) ON DELETE CASCADE
            );
            """
        conn.executescript(schema)