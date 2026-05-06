from __future__ import annotations

import json
import logging
import time
from collections import deque

from smart_room_twin.anomaly import detect_anomalies
from smart_room_twin.config import get_settings
from smart_room_twin.models import RoomTelemetry
from smart_room_twin.storage import TwinStorage

logger = logging.getLogger(__name__)


def _telemetry_from_payload(payload: bytes) -> RoomTelemetry:
    data = json.loads(payload.decode("utf-8"))
    return RoomTelemetry(**data)


def main() -> None:
    import paho.mqtt.client as mqtt

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = get_settings()
    storage = TwinStorage(settings.sqlite_path)
    history: deque[RoomTelemetry] = deque(maxlen=120)

    def on_connect(client: mqtt.Client, _userdata: object, _flags: object, reason_code: object, _properties: object) -> None:
        logger.info("Connected to MQTT broker with reason code %s", reason_code)
        client.subscribe(settings.mqtt_topic, qos=1)

    def on_disconnect(_client: mqtt.Client, _userdata: object, _flags: object, reason_code: object, _properties: object) -> None:
        logger.warning("Disconnected from MQTT broker with reason code %s; client will retry", reason_code)

    def on_message(_client: mqtt.Client, _userdata: object, message: mqtt.MQTTMessage) -> None:
        try:
            process_message(message.payload, storage, history)
        except Exception:
            logger.exception("Failed to process MQTT message safely")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    connect_with_retry(client, settings.mqtt_host, settings.mqtt_port)
    client.loop_forever()


def process_message(payload: bytes, storage: TwinStorage, history: deque[RoomTelemetry]) -> None:
    telemetry = _telemetry_from_payload(payload)
    health = detect_anomalies(telemetry, history)
    storage.insert_telemetry(telemetry, health.alerts)
    history.append(telemetry)
    logger.info("%s %s score=%s alerts=%s", telemetry.timestamp, health.status, health.score, len(health.alerts))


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
