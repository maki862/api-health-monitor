from fastapi import FastAPI, HTTPException, Query
import sqlite3
from contextlib import asynccontextmanager

from app.schemas import TargetCreate, TargetResponse, CheckLogResponse, AlertStateResponse, TargetStatsResponse
from app.repository import create_target, list_targets, get_target_by_id, delete_target, list_check_logs, \
    get_alert_state, get_target_stats
from app.config import DatabaseConfig
from app.database import init_db
from app.services import run_check_for_target


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db(db_path=DatabaseConfig.DB_PATH)
    yield


app = FastAPI(title="API Health Monitor", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/targets", response_model=TargetResponse, status_code=201)
def create_target_api(payload: TargetCreate):
    try:
        return create_target(**payload.model_dump(), db_path=DatabaseConfig.DB_PATH)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Target with this url and method already exists")


@app.get("/targets", response_model=list[TargetResponse])
def list_targets_api():
    return list_targets(db_path=DatabaseConfig.DB_PATH)


@app.get("/targets/{target_id}", response_model=TargetResponse)
def get_target_api_by_id(target_id: int):
    target = get_target_by_id(target_id, db_path=DatabaseConfig.DB_PATH)

    if target is None:
        raise HTTPException(status_code=404, detail="Target API not found")

    return target


@app.delete("/targets/{target_id}", status_code=204)
def delete_target_api(target_id: int):
    deleted = delete_target(target_id, db_path=DatabaseConfig.DB_PATH)

    if not deleted:
        raise HTTPException(status_code=404, detail="Target API not found")


@app.post("/targets/{target_id}/check", response_model=CheckLogResponse, status_code=200)
def create_check_log_api(target_id: int):
    checked = run_check_for_target(target_id, db_path=DatabaseConfig.DB_PATH)
    if checked is None:
        raise HTTPException(status_code=404, detail="Target API not found")
    return checked


@app.get("/targets/{target_id}/logs", response_model=list[CheckLogResponse])
def get_list_check_logs_api(target_id: int, limit: int = Query(default=20, ge=1, le=100)):
    if not get_target_by_id(target_id, db_path=DatabaseConfig.DB_PATH):
        raise HTTPException(status_code=404, detail="Target API not found")
    return list_check_logs(target_id, limit=limit, db_path=DatabaseConfig.DB_PATH)


@app.get("/targets/{target_id}/status", response_model=AlertStateResponse)
def get_alert_state_api(target_id: int):
    if not get_target_by_id(target_id, db_path=DatabaseConfig.DB_PATH):
        raise HTTPException(status_code=404, detail="Target API not found")

    res = get_alert_state(target_id, db_path=DatabaseConfig.DB_PATH)

    if res is None:
        return {"target_id": target_id, "status": "unknown", "consecutive_failures": 0, "last_error": None,
                "last_checked_at": None, "last_alerted_at": None, "updated_at": None}

    return res


@app.get("/targets/{target_id}/stats", response_model=TargetStatsResponse)
def get_target_stats_api(target_id: int):
    if not get_target_by_id(target_id, db_path=DatabaseConfig.DB_PATH):
        raise HTTPException(status_code=404, detail="Target API not found")
    return get_target_stats(target_id, db_path=DatabaseConfig.DB_PATH)
