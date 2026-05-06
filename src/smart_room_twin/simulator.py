from __future__ import annotations

import json
import logging
import random
import time
from pathlib import Path

from smart_room_twin.config import get_settings
from smart_room_twin.control import DEFAULT_CONTROL, read_control
from smart_room_twin.models import RoomTelemetry

logger = logging.getLogger(__name__)


class SmartRoomSimulator:
    def __init__(self, room_id: str, control_path: Path) -> None:
        self.room_id = room_id
        self.control_path = control_path
        self.temperature_c = 24.5
        self.humidity_pct = 48.0
        self.occupancy = 3
        self.energy_kw = 1.2

    def next_reading(self) -> RoomTelemetry:
        control = self._read_control()
        target = float(control["target_temperature_c"])
        occupancy = self._resolve_occupancy(control)
        hvac_mode = self._hvac_mode(target)

        self.temperature_c += (target - self.temperature_c) * 0.08 + random.uniform(-0.25, 0.25)
        self.humidity_pct += random.uniform(-1.2, 1.2) + occupancy * 0.03
        self.humidity_pct = min(78.0, max(35.0, self.humidity_pct))

        base_energy = 0.35 + occupancy * 0.12
        hvac_energy = 1.1 if hvac_mode in {"cooling", "heating"} else 0.25
        energy_kw = base_energy + hvac_energy + random.uniform(-0.1, 0.18)
        co2_ppm = 420 + occupancy * 85 + random.uniform(-30, 45)
        light_lux = 120 + occupancy * 42 + random.uniform(-25, 35)

        if control.get("inject_anomaly"):
            anomaly = random.choice(["temp", "energy", "co2"])
            if anomaly == "temp":
                self.temperature_c += random.uniform(3.0, 4.5)
            elif anomaly == "energy":
                energy_kw += random.uniform(1.8, 2.5)
            else:
                co2_ppm += random.uniform(500, 750)

        self.occupancy = occupancy
        self.energy_kw = energy_kw

        return RoomTelemetry.now(
            room_id=self.room_id,
            temperature_c=self.temperature_c,
            humidity_pct=self.humidity_pct,
            occupancy=occupancy,
            energy_kw=energy_kw,
            co2_ppm=co2_ppm,
            light_lux=light_lux,
            hvac_mode=hvac_mode,
            target_temperature_c=target,
        )

    def _hvac_mode(self, target: float) -> str:
        if self.temperature_c > target + 0.5:
            return "cooling"
        if self.temperature_c < target - 0.5:
            return "heating"
        return "idle"

    def _resolve_occupancy(self, control: dict[str, object]) -> int:
        mode = str(control.get("occupancy_mode", "auto"))
        if mode == "manual":
            return int(control.get("manual_occupancy", 0))
        drift = random.choice([-1, 0, 0, 1])
        return min(10, max(0, self.occupancy + drift))

    def _read_control(self) -> dict[str, object]:
        return read_control(self.control_path)


def main() -> None:
    import paho.mqtt.client as mqtt

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = get_settings()
    simulator = SmartRoomSimulator(settings.room_id, settings.control_path)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    connect_with_retry(client, settings.mqtt_host, settings.mqtt_port)

    logger.info("Publishing telemetry to mqtt://%s:%s/%s", settings.mqtt_host, settings.mqtt_port, settings.mqtt_topic)
    while True:
        reading = simulator.next_reading()
        result = client.publish(settings.mqtt_topic, json.dumps(reading.to_dict()), qos=1)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            logger.warning("Publish returned MQTT result code %s", result.rc)
        logger.info("Published telemetry: %s", json.dumps(reading.to_dict()))
        time.sleep(settings.sim_interval_seconds)


def connect_with_retry(client: object, host: str, port: int, attempts: int = 20) -> None:
    for attempt in range(1, attempts + 1):
        try:
            client.connect(host, port)
            return
        except OSError as exc:
            if attempt == attempts:
                raise
            logger.warning("MQTT broker not ready (%s); retrying %s/%s", exc, attempt, attempts)
            time.sleep(2)


if __name__ == "__main__":
    main()
