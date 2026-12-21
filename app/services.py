from pathlib import Path

from app.config import DatabaseConfig
from app.repository import get_target_by_id, create_check_log
from app.prober import probe_target


def run_check_for_target(target_id: int, db_path: Path = DatabaseConfig.DB_PATH) -> dict | None:
    monitor_target = get_target_by_id(target_id, db_path=db_path)
    if monitor_target is None:
        return None

    res = probe_target(url=monitor_target["url"], method=monitor_target["method"],
                       timeout_seconds=monitor_target["timeout_seconds"],
                       expected_keyword=monitor_target["expected_status"],
                       expected_status=monitor_target["expected_keyword"])

    return create_check_log(target_id, **res, db_path=db_path)
