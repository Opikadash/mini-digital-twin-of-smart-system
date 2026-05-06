from __future__ import annotations

import sqlite3
import time
import logging
from pathlib import Path

from smart_room_twin.anomaly import Alert
from smart_room_twin.models import RoomTelemetry

logger = logging.getLogger(__name__)


class TwinStorage:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    temperature_c REAL NOT NULL,
                    humidity_pct REAL NOT NULL,
                    occupancy INTEGER NOT NULL,
                    energy_kw REAL NOT NULL,
                    co2_ppm REAL NOT NULL,
                    light_lux REAL NOT NULL,
                    hvac_mode TEXT NOT NULL,
                    target_temperature_c REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    code TEXT NOT NULL,
                    message TEXT NOT NULL
                )
                """
            )

    def insert_telemetry(self, telemetry: RoomTelemetry, alerts: list[Alert]) -> None:
        self._with_retry(lambda: self._insert_telemetry_once(telemetry, alerts))

    def _insert_telemetry_once(self, telemetry: RoomTelemetry, alerts: list[Alert]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO telemetry (
                    room_id, timestamp, temperature_c, humidity_pct, occupancy,
                    energy_kw, co2_ppm, light_lux, hvac_mode, target_temperature_c
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    telemetry.room_id,
                    telemetry.timestamp,
                    telemetry.temperature_c,
                    telemetry.humidity_pct,
                    telemetry.occupancy,
                    telemetry.energy_kw,
                    telemetry.co2_ppm,
                    telemetry.light_lux,
                    telemetry.hvac_mode,
                    telemetry.target_temperature_c,
                ),
            )
            conn.executemany(
                """
                INSERT INTO alerts (timestamp, severity, code, message)
                VALUES (?, ?, ?, ?)
                """,
                [(telemetry.timestamp, alert.severity, alert.code, alert.message) for alert in alerts],
            )

    def latest(self, limit: int = 300) -> list[RoomTelemetry]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT room_id, timestamp, temperature_c, humidity_pct, occupancy,
                       energy_kw, co2_ppm, light_lux, hvac_mode, target_temperature_c
                FROM telemetry
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [_row_to_telemetry(row) for row in reversed(rows)]

    def _with_retry(self, operation, attempts: int = 3) -> None:
        for attempt in range(1, attempts + 1):
            try:
                operation()
                return
            except sqlite3.OperationalError as exc:
                if "locked" not in str(exc).lower() or attempt == attempts:
                    logger.exception("Database write failed")
                    raise
                logger.warning("Database locked; retrying safe write %s/%s", attempt, attempts)
                time.sleep(0.25 * attempt)


def _row_to_telemetry(row: sqlite3.Row) -> RoomTelemetry:
    return RoomTelemetry(
        room_id=row["room_id"],
        timestamp=row["timestamp"],
        temperature_c=row["temperature_c"],
        humidity_pct=row["humidity_pct"],
        occupancy=row["occupancy"],
        energy_kw=row["energy_kw"],
        co2_ppm=row["co2_ppm"],
        light_lux=row["light_lux"],
        hvac_mode=row["hvac_mode"],
        target_temperature_c=row["target_temperature_c"],
    )
