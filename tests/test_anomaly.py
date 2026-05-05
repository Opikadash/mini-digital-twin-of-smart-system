from smart_room_twin.anomaly import detect_anomalies
from smart_room_twin.models import RoomTelemetry


def telemetry(**overrides):
    values = {
        "room_id": "room-101",
        "timestamp": "2026-05-05T00:00:00+00:00",
        "temperature_c": 24.0,
        "humidity_pct": 45.0,
        "occupancy": 3,
        "energy_kw": 1.2,
        "co2_ppm": 550.0,
        "light_lux": 280.0,
        "hvac_mode": "idle",
        "target_temperature_c": 24.0,
    }
    values.update(overrides)
    return RoomTelemetry(**values)


def test_detects_wasted_energy_when_room_is_empty():
    health = detect_anomalies(telemetry(occupancy=0, energy_kw=2.6))

    assert health.status == "Watch" or health.status == "Critical"
    assert any(alert.code == "WASTED_ENERGY" for alert in health.alerts)


def test_detects_temperature_spike_against_previous_reading():
    previous = telemetry(temperature_c=23.0)
    current = telemetry(temperature_c=27.0)

    health = detect_anomalies(current, [previous])

    assert any(alert.code == "TEMP_SPIKE" for alert in health.alerts)


def test_healthy_state_has_full_score():
    health = detect_anomalies(telemetry())

    assert health.status == "Healthy"
    assert health.score == 100
    assert health.alerts == []

