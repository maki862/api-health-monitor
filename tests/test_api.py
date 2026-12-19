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
