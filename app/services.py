from pathlib import Path

from app.config import DatabaseConfig
from app.repository import get_target_by_id, create_check_log, get_alert_state, upsert_alert_state
from app.prober import probe_target


def run_check_for_target(target_id: int, db_path: Path = DatabaseConfig.DB_PATH) -> dict | None:
    """执行完整拨测闭环：查目标 -> 发起拨测 -> 写入 check_logs -> 更新 alert_states。

    目标不存在时返回 None（由路由层转成 404）。
    """
    monitor_target = get_target_by_id(target_id, db_path=db_path)
    if monitor_target is None:
        return None

    res = probe_target(url=monitor_target["url"], method=monitor_target["method"],
                       timeout_seconds=monitor_target["timeout_seconds"],
                       expected_status=monitor_target["expected_status"],
                       expected_keyword=monitor_target["expected_keyword"])

    log = create_check_log(target_id, **res, db_path=db_path)

    prev = get_alert_state(target_id, db_path=db_path)

    old_status = prev["status"] if prev else "unknown"
    old_consecutive_failures = prev["consecutive_failures"] if prev else 0
    old_last_alerted_at = prev["last_alerted_at"] if prev else None

    if res["is_success"]:
        new_consecutive_failures, new_status, new_last_error, new_last_alerted_at = 0, "healthy", None, old_last_alerted_at
    else:
        new_consecutive_failures = old_consecutive_failures + 1
        new_last_error = log["error_message"]
        if new_consecutive_failures < monitor_target["failure_threshold"]:
            new_status = old_status
            new_last_alerted_at = old_last_alerted_at
        else:
            new_status = "alerting"
            new_last_alerted_at = log["checked_at"]

    upsert_alert_state(target_id, status=new_status, consecutive_failures=new_consecutive_failures,
                       last_error=new_last_error, last_checked_at=log["checked_at"],
                       last_alerted_at=new_last_alerted_at, db_path=db_path)

    return log
