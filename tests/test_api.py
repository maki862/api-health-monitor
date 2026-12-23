from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.database import init_db
from app.config import DatabaseConfig
from app.main import app


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    test_db = tmp_path / "test_api.db"
    init_db(test_db)
    monkeypatch.setattr(DatabaseConfig, "DB_PATH", test_db)
    return TestClient(app)


def test_create_normal(client: TestClient):
    resp = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    assert resp.status_code == 201
    assert resp.json()["name"] == "Tom"
    assert resp.json()["id"] == 1


def test_repeat_create(client: TestClient):
    resp = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    re_resp = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    assert resp.status_code == 201
    assert re_resp.status_code == 409


def test_blocks_data(client: TestClient):
    resp = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com", "method": "DELETE"})
    assert resp.status_code == 422


def test_select_list_targets(client: TestClient):
    resp = client.get("/targets")
    assert resp.status_code == 200 and resp.json() == []
    resp_p = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    list_resp = client.get("/targets")
    assert len(list_resp.json()) == 1
    assert list_resp.status_code == 200 and list_resp.json()[0]["name"] == "Tom"


def test_select_one_target(client: TestClient):
    resp_p = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    target_id = resp_p.json()["id"]
    resp_g = client.get(f"/targets/{target_id}")

    assert resp_g.status_code == 200 and resp_g.json()["name"] == "Tom"


def test_select_not_exists_target(client: TestClient):
    resp = client.get("/targets/999")

    assert resp.status_code == 404


def test_success_delete(client: TestClient):
    resp_p = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    target_id = resp_p.json()["id"]
    resp_d = client.delete(f"/targets/{target_id}")

    assert resp_d.status_code == 204

    resp_g = client.get(f"/targets/{target_id}")

    assert resp_g.status_code == 404


def test_not_exist_delete(client: TestClient):
    resp = client.delete("/targets/999")

    assert resp.status_code == 404


def test_create_log_success(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    fake_data = {"is_success": 1, "status_code": 200, "latency_ms": 5.0, "error_message": None}

    def fake_probe(*args, **kwargs):
        return fake_data

    monkeypatch.setattr("app.services.probe_target", fake_probe)
    resp_created = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    target_id = resp_created.json()["id"]
    resp_checked = client.post(f"/targets/{target_id}/check")

    assert resp_checked.status_code == 200
    assert resp_checked.json()["target_id"] == target_id
    assert resp_checked.json()["is_success"] == 1
    assert resp_checked.json()["status_code"] == 200


def test_create_not_exist_fail(client: TestClient):
    resp = client.post("/targets/999/check")

    assert resp.status_code == 404


def test_get_list_check_logs_success(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    fake_data = {"is_success": 1, "status_code": 200, "latency_ms": 4.0, "error_message": None}

    def fake_probe(*args, **kwargs):
        return fake_data

    monkeypatch.setattr("app.services.probe_target", fake_probe)
    resp_created = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    target_id = resp_created.json()["id"]
    client.post(f"/targets/{target_id}/check")
    client.post(f"/targets/{target_id}/check")
    client.post(f"/targets/{target_id}/check")
    resp_checked = client.get(f"/targets/{target_id}/logs?limit=2")

    assert resp_checked.status_code == 200
    assert len(resp_checked.json()) == 2
    assert resp_checked.json()[0]["id"] > resp_checked.json()[1]["id"]


def test_get_list_check_logs_fail(client: TestClient):
    resp_one = client.get("/targets/999/logs")

    assert resp_one.status_code == 404

    resp_two = client.get("/targets/999/logs?limit=0")

    assert resp_two.status_code == 422


def test_target_exists(client: TestClient):
    resp = client.get("/targets/999/status")

    assert resp.status_code == 404


def test_new_target_not_probe(client: TestClient):
    resp_created = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    target_id = resp_created.json()["id"]
    resp_status = client.get(f"/targets/{target_id}/status")

    assert resp_status.status_code == 200
    assert resp_status.json()["status"] == "unknown"
    assert resp_status.json()["consecutive_failures"] == 0
    assert resp_status.json()["last_checked_at"] is None


def test_self_heal_after_alerting_by_api(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    resp_created = client.post("/targets",
                               json={"name": "Tom", "failure_threshold": 2, "url": "https://www.google.com"})
    target_id = resp_created.json()["id"]
    fake_data = {"is_success": 0, "status_code": 404, "latency_ms": 5.0,
                 "error_message": "Expected status 200, got 404"}

    def fake_probe(*args, **kwargs):
        return fake_data

    monkeypatch.setattr("app.services.probe_target", fake_probe)
    client.post(f"/targets/{target_id}/check")
    client.post(f"/targets/{target_id}/check")
    resp_status_fail = client.get(f"/targets/{target_id}/status")

    assert resp_status_fail.status_code == 200
    assert resp_status_fail.json()["status"] == "alerting"
    assert resp_status_fail.json()["consecutive_failures"] == 2

    fake_data = {"is_success": 1, "status_code": 200, "latency_ms": 5.0, "error_message": None}
    client.post(f"/targets/{target_id}/check")
    resp_status_success = client.get(f"/targets/{target_id}/status")

    assert resp_status_success.status_code == 200
    assert resp_status_success.json()["status"] == "healthy"
    assert resp_status_success.json()["consecutive_failures"] == 0


def test_many_targets_stats(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    resp_created = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    target_id = resp_created.json()["id"]
    fake_data = {"is_success": 1, "status_code": 200, "latency_ms": 10.0, "error_message": None}

    def fake_probe(*args, **kwargs):
        return fake_data

    monkeypatch.setattr("app.services.probe_target", fake_probe)
    client.post(f"/targets/{target_id}/check")
    fake_data = {"is_success": 1, "status_code": 200, "latency_ms": 20.0, "error_message": None}
    client.post(f"/targets/{target_id}/check")
    fake_data = {"is_success": 0, "status_code": 200, "latency_ms": None, "error_message": None}
    client.post(f"/targets/{target_id}/check")
    resp_stats = client.get(f"/targets/{target_id}/stats")

    assert resp_stats.status_code == 200
    assert resp_stats.json()["target_id"] == target_id
    assert resp_stats.json()["total_checks"] == 3
    assert resp_stats.json()["success_checks"] == 2
    assert resp_stats.json()["failed_checks"] == 1
    assert resp_stats.json()["success_rate"] == 66.67
    assert resp_stats.json()["avg_latency_ms"] == 15.0


def test_target_exist_but_zero_record(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    resp_created = client.post("/targets", json={"name": "Tom", "url": "https://www.google.com"})
    target_id = resp_created.json()["id"]

    resp_stats = client.get(f"/targets/{target_id}/stats")

    assert resp_stats.status_code == 200
    assert resp_stats.json()["total_checks"] == 0
    assert resp_stats.json()["success_checks"] == 0
    assert resp_stats.json()["failed_checks"] == 0
    assert resp_stats.json()["success_rate"] == 0.0
    assert resp_stats.json()["avg_latency_ms"] is None


def test_target_not_exist(client: TestClient):
    resp_stats = client.get(f"/targets/999/stats")

    assert resp_stats.status_code == 404
