from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_CONTROL: dict[str, Any] = {
    "target_temperature_c": 24.0,
    "occupancy_mode": "auto",
    "manual_occupancy": 3,
    "inject_anomaly": False,
}


def read_control(control_path: Path) -> dict[str, Any]:
    if not control_path.exists():
        return DEFAULT_CONTROL.copy()
    try:
        with control_path.open("r", encoding="utf-8") as file:
            return DEFAULT_CONTROL | json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("Failed to read control file %s: %s", control_path, exc)
        return DEFAULT_CONTROL.copy()


def write_control(control_path: Path, updates: dict[str, Any]) -> dict[str, Any]:
    control = DEFAULT_CONTROL | sanitize_control(updates)
    control_path.parent.mkdir(parents=True, exist_ok=True)
    with control_path.open("w", encoding="utf-8") as file:
        json.dump(control, file, indent=2)
    return control


def sanitize_control(updates: dict[str, Any]) -> dict[str, Any]:
    control: dict[str, Any] = {}
    if "target_temperature_c" in updates:
        control["target_temperature_c"] = min(30.0, max(18.0, float(updates["target_temperature_c"])))
    if "occupancy_mode" in updates:
        mode = str(updates["occupancy_mode"]).lower()
        control["occupancy_mode"] = mode if mode in {"auto", "manual"} else DEFAULT_CONTROL["occupancy_mode"]
    if "manual_occupancy" in updates:
        control["manual_occupancy"] = min(10, max(0, int(updates["manual_occupancy"])))
    if "inject_anomaly" in updates:
        control["inject_anomaly"] = bool(updates["inject_anomaly"])
    return control

