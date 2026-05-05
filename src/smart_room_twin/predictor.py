from __future__ import annotations

import numpy as np

from smart_room_twin.models import RoomTelemetry


def predict_next_value(values: list[float]) -> float | None:
    if len(values) < 4:
        return None
    y = np.array(values[-20:], dtype=float)
    x = np.arange(len(y), dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    return round(float(slope * len(y) + intercept), 2)


def predict_next_temperature(history: list[RoomTelemetry]) -> float | None:
    return predict_next_value([point.temperature_c for point in history])


def predict_next_energy(history: list[RoomTelemetry]) -> float | None:
    return predict_next_value([point.energy_kw for point in history])

