from collections import deque
import json

from smart_room_twin.models import RoomTelemetry
from smart_room_twin.processor import process_message
from smart_room_twin.storage import TwinStorage


def test_process_message_stores_telemetry(tmp_path):
    storage = TwinStorage(tmp_path / "room.db")
    history = deque(maxlen=10)
    telemetry = RoomTelemetry.now(
        room_id="room-101",
        temperature_c=24,
        humidity_pct=50,
        occupancy=2,
        energy_kw=1.4,
        co2_ppm=620,
        light_lux=280,
        hvac_mode="idle",
        target_temperature_c=24,
    )

    process_message(json.dumps(telemetry.to_dict()).encode("utf-8"), storage, history)

    assert len(storage.latest()) == 1
    assert len(history) == 1
