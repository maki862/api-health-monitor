import requests
import time


def probe_target(url: str, method: str = "GET", timeout_seconds: float = 5.0, expected_status: int = 200,
                 expected_keyword: str | None = None) -> dict:
    start = time.perf_counter()
    try:
        resp = requests.request(method, url, timeout=timeout_seconds)
        ms = round((time.perf_counter() - start) * 1000, 2)

    except requests.RequestException as exc:
        ms = round((time.perf_counter() - start) * 1000, 2)
        return {"is_success": 0, "status_code": None, "latency_ms": ms, "error_message": str(exc)}

    else:
        if resp.status_code != expected_status:
            return {"is_success": 0, "status_code": resp.status_code, "latency_ms": ms,
                    "error_message": f"Expected status {expected_status}, got {resp.status_code}"}
        if expected_keyword:
            if expected_keyword not in resp.text:
                return {"is_success": 0, "status_code": resp.status_code, "latency_ms": ms,
                        "error_message": f"Expected keyword '{expected_keyword}' not found"}

    return {"is_success": 1, "status_code": resp.status_code, "latency_ms": ms, "error_message": None}
