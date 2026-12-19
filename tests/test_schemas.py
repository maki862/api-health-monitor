from pydantic import ValidationError
import pytest

from app.schemas import TargetCreate, TargetResponse


def test_min_normal_input():
    created = TargetCreate(name="Tom", url="https://example.com")

    assert created.name == "Tom"
    assert created.method == "GET"
    assert created.timeout_seconds == 5.0
    assert created.expected_status == 200
    assert created.expected_keyword is None
    assert created.failure_threshold == 3
    assert created.is_active == 1


def test_blocks_data():
    with pytest.raises(ValidationError):
        TargetCreate(name="Tom", url="https://example.com", method="DELETE")

    with pytest.raises(ValidationError):
        TargetCreate(name="Tom", url="https://example.com", timeout_seconds=-1.0)

    with pytest.raises(ValidationError):
        TargetCreate(name="Tom", url="https://example.com", failure_threshold=0)


def test_response_model():
    data = {"id": 1, "name": "Tom", "url": "https://example.com", "created_at": "2020-01-20T00:00:00Z",
            "updated_at": "2020-01-20T00:00:00Z"}
    resp = TargetResponse(**data)

    assert resp.id == 1 and resp.created_at == "2020-01-20T00:00:00Z" and resp.updated_at == "2020-01-20T00:00:00Z"
