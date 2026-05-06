from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from smart_room_twin.anomaly import detect_anomalies
from smart_room_twin.config import get_settings
from smart_room_twin.control import read_control, write_control
from smart_room_twin.models import RoomTelemetry
from smart_room_twin.storage import TwinStorage

app = FastAPI(
    title="Smart Room Digital Twin API",
    description="REST API for querying and controlling the smart room digital twin.",
    version="1.1.0",
)


class ControlUpdate(BaseModel):
    target_temperature_c: float | None = Field(default=None, ge=18.0, le=30.0)
    occupancy_mode: Literal["auto", "manual"] | None = None
    manual_occupancy: int | None = Field(default=None, ge=0, le=10)
    inject_anomaly: bool | None = None


def storage() -> TwinStorage:
    return TwinStorage(get_settings().sqlite_path)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "Smart Room Digital Twin API",
        "docs": "/docs",
        "state": "/state",
        "history": "/history",
        "health": "/health",
    }


@app.get("/state")
def get_state() -> dict[str, object]:
    history = storage().latest(limit=120)
    current = _current_or_404(history)
    health = detect_anomalies(current, history[:-1])
    return {"state": current.to_dict(), "health": _health_to_dict(health)}


@app.get("/history")
def get_history(limit: int = Query(default=100, ge=1, le=1000)) -> dict[str, object]:
    telemetry = storage().latest(limit=limit)
    return {"count": len(telemetry), "items": [point.to_dict() for point in telemetry]}


@app.get("/health")
def get_health() -> dict[str, object]:
    history = storage().latest(limit=120)
    current = _current_or_404(history)
    return _health_to_dict(detect_anomalies(current, history[:-1]))


@app.post("/control")
def update_control(update: ControlUpdate) -> dict[str, object]:
    settings = get_settings()
    current = read_control(settings.control_path)
    updates = update.dict(exclude_none=True)
    control = write_control(settings.control_path, current | updates)
    return {"control": control}


def _current_or_404(history: list[RoomTelemetry]) -> RoomTelemetry:
    if not history:
        raise HTTPException(status_code=404, detail="No telemetry is available yet.")
    return history[-1]


def _health_to_dict(health: object) -> dict[str, object]:
    return {
        "score": health.score,
        "status": health.status,
        "alerts": [alert.__dict__ for alert in health.alerts],
    }
