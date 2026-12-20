import pytest
import requests

from app.prober import probe_target


class FakeResp:
    def __init__(self, status_code: int = 200, text: str = ""):
        self.status_code, self.text = status_code, text


def test_ping_probe_target_ok(monkeypatch: pytest.MonkeyPatch):
    def fake_rep(*args, **kwargs):
        return FakeResp(200, "hello")

    monkeypatch.setattr("requests.request", fake_rep)
    res = probe_target(url="https://google.com", expected_keyword="hello")

    assert res["is_success"] == 1
    assert res["latency_ms"] >= 0
    assert res["status_code"] == 200 and res["error_message"] is None


def test_ping_probe_target_status_error(monkeypatch: pytest.MonkeyPatch):
    def fake_rep(*args, **kwargs):
        return FakeResp(404, "hello")

    monkeypatch.setattr("requests.request", fake_rep)
    res = probe_target(url="https://google.com")

    assert res["is_success"] == 0
    assert res["latency_ms"] >= 0
    assert res["status_code"] == 404 and "Expected status 200, got 404" in res["error_message"]


def test_ping_probe_target_keyword_error(monkeypatch: pytest.MonkeyPatch):
    def fake_rep(*args, **kwargs):
        return FakeResp(200, "hello")

    monkeypatch.setattr("requests.request", fake_rep)
    res = probe_target(url="https://google.com", expected_keyword="aaa")

    assert res["is_success"] == 0
    assert res["latency_ms"] >= 0
    assert res["status_code"] == 200 and "Expected keyword 'aaa' not found" in res["error_message"]


def test_ping_probe_target_timeout(monkeypatch: pytest.MonkeyPatch):
    def fake_rep(*args, **kwargs):
        raise requests.Timeout("timed out")

    monkeypatch.setattr("requests.request", fake_rep)
    res = probe_target(url="https://google.com")

    assert res["is_success"] == 0
    assert res["status_code"] is None and "timed out" in res["error_message"]
