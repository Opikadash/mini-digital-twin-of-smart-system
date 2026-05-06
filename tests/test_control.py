from smart_room_twin.control import read_control, write_control


def test_write_control_sanitizes_values(tmp_path):
    path = tmp_path / "control.json"

    control = write_control(
        path,
        {
            "target_temperature_c": 99,
            "occupancy_mode": "invalid",
            "manual_occupancy": -4,
            "inject_anomaly": True,
        },
    )

    assert control["target_temperature_c"] == 30.0
    assert control["occupancy_mode"] == "auto"
    assert control["manual_occupancy"] == 0
    assert control["inject_anomaly"] is True
    assert read_control(path) == control

