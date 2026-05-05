from __future__ import annotations

import json
import time
from collections import deque

from smart_room_twin.anomaly import detect_anomalies
from smart_room_twin.config import get_settings
from smart_room_twin.models import RoomTelemetry
from smart_room_twin.storage import TwinStorage


def _telemetry_from_payload(payload: bytes) -> RoomTelemetry:
    data = json.loads(payload.decode("utf-8"))
    return RoomTelemetry(**data)


def main() -> None:
    import paho.mqtt.client as mqtt

    settings = get_settings()
    storage = TwinStorage(settings.sqlite_path)
    history: deque[RoomTelemetry] = deque(maxlen=120)

    def on_connect(client: mqtt.Client, _userdata: object, _flags: object, reason_code: object, _properties: object) -> None:
        print(f"Connected to MQTT broker with reason code {reason_code}")
        client.subscribe(settings.mqtt_topic, qos=1)

    def on_message(_client: mqtt.Client, _userdata: object, message: mqtt.MQTTMessage) -> None:
        try:
            telemetry = _telemetry_from_payload(message.payload)
            health = detect_anomalies(telemetry, history)
            storage.insert_telemetry(telemetry, health.alerts)
            history.append(telemetry)
            print(f"{telemetry.timestamp} {health.status} score={health.score} alerts={len(health.alerts)}")
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            print(f"Skipping invalid telemetry payload: {exc}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    connect_with_retry(client, settings.mqtt_host, settings.mqtt_port)
    client.loop_forever()


def connect_with_retry(client: object, host: str, port: int, attempts: int = 20) -> None:
    for attempt in range(1, attempts + 1):
        try:
            client.connect(host, port)
            return
        except OSError as exc:
            if attempt == attempts:
                raise
            print(f"MQTT broker not ready ({exc}); retrying {attempt}/{attempts}")
            time.sleep(2)


if __name__ == "__main__":
    main()
