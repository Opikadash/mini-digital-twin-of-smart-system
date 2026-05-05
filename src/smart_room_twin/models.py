from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class RoomTelemetry:
    room_id: str
    timestamp: str
    temperature_c: float
    humidity_pct: float
    occupancy: int
    energy_kw: float
    co2_ppm: float
    light_lux: float
    hvac_mode: str
    target_temperature_c: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def now(
        cls,
        room_id: str,
        temperature_c: float,
        humidity_pct: float,
        occupancy: int,
        energy_kw: float,
        co2_ppm: float,
        light_lux: float,
        hvac_mode: str,
        target_temperature_c: float,
    ) -> "RoomTelemetry":
        return cls(
            room_id=room_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            temperature_c=round(temperature_c, 2),
            humidity_pct=round(humidity_pct, 2),
            occupancy=int(max(0, occupancy)),
            energy_kw=round(max(0.0, energy_kw), 2),
            co2_ppm=round(max(350.0, co2_ppm), 2),
            light_lux=round(max(0.0, light_lux), 2),
            hvac_mode=hvac_mode,
            target_temperature_c=round(target_temperature_c, 2),
        )

