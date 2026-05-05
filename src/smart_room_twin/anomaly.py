from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from smart_room_twin.models import RoomTelemetry


@dataclass(frozen=True)
class Alert:
    severity: str
    code: str
    message: str


@dataclass(frozen=True)
class TwinHealth:
    score: int
    status: str
    alerts: list[Alert]


def detect_anomalies(current: RoomTelemetry, history: Iterable[RoomTelemetry] = ()) -> TwinHealth:
    alerts: list[Alert] = []
    previous = list(history)[-1:] or []

    if current.temperature_c >= 30:
        alerts.append(Alert("critical", "HIGH_TEMP", "Temperature is above comfort threshold."))
    elif current.temperature_c >= 27:
        alerts.append(Alert("warning", "WARM_ROOM", "Room temperature is trending high."))

    if current.humidity_pct >= 70:
        alerts.append(Alert("warning", "HIGH_HUMIDITY", "Humidity is high and may affect comfort."))

    if current.co2_ppm >= 1200:
        alerts.append(Alert("critical", "HIGH_CO2", "CO2 level suggests poor ventilation."))
    elif current.co2_ppm >= 900:
        alerts.append(Alert("warning", "ELEVATED_CO2", "CO2 level is rising."))

    if current.occupancy == 0 and current.energy_kw >= 2.0:
        alerts.append(Alert("critical", "WASTED_ENERGY", "High energy usage while the room is unoccupied."))

    if previous:
        last = previous[0]
        if abs(current.temperature_c - last.temperature_c) >= 3:
            alerts.append(Alert("warning", "TEMP_SPIKE", "Sudden temperature change detected."))
        if current.energy_kw - last.energy_kw >= 1.5:
            alerts.append(Alert("warning", "ENERGY_SPIKE", "Sudden energy usage spike detected."))

    score = _health_score(alerts)
    if score >= 85:
        status = "Healthy"
    elif score >= 65:
        status = "Watch"
    else:
        status = "Critical"

    return TwinHealth(score=score, status=status, alerts=alerts)


def _health_score(alerts: list[Alert]) -> int:
    score = 100
    for alert in alerts:
        score -= 25 if alert.severity == "critical" else 12
    return max(0, score)

