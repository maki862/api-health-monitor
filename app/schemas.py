from pydantic import BaseModel, Field
from typing import Literal


class TargetCreate(BaseModel):
    name: str = Field(min_length=1)
    url: str = Field(min_length=1)
    method: Literal["GET", "POST", "HEAD"] = "GET"
    timeout_seconds: float = Field(default=5.0, gt=0)
    expected_status: int = Field(default=200, ge=100, le=599)
    expected_keyword: str | None = None
    failure_threshold: int = Field(default=3, ge=1)
    is_active: Literal[0, 1] = 1


class TargetResponse(TargetCreate):
    id: int
    created_at: str
    updated_at: str


class CheckLogResponse(BaseModel):
    id: int
    target_id: int
    is_success: Literal[0, 1]
    status_code: int | None = None
    latency_ms: float | None = None
    error_message: str | None = None
    checked_at: str
