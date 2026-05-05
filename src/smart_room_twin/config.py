from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _path_from_env(name: str, default: str) -> Path:
    return Path(os.getenv(name, default)).expanduser()


@dataclass(frozen=True)
class Settings:
    mqtt_host: str = os.getenv("MQTT_HOST", "localhost")
    mqtt_port: int = int(os.getenv("MQTT_PORT", "1883"))
    mqtt_topic: str = os.getenv("MQTT_TOPIC", "smart-room/telemetry")
    sqlite_path: Path = _path_from_env("SQLITE_PATH", "data/smart_room.db")
    control_path: Path = _path_from_env("CONTROL_PATH", "data/control.json")
    sim_interval_seconds: float = float(os.getenv("SIM_INTERVAL_SECONDS", "1.5"))
    room_id: str = os.getenv("ROOM_ID", "room-101")


def get_settings() -> Settings:
    settings = Settings()
    settings.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    settings.control_path.parent.mkdir(parents=True, exist_ok=True)
    return settings

