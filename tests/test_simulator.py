from smart_room_twin.simulator import SmartRoomSimulator


def test_simulator_generates_valid_telemetry(tmp_path):
    simulator = SmartRoomSimulator("room-101", tmp_path / "control.json")

    reading = simulator.next_reading()

    assert reading.room_id == "room-101"
    assert 0 <= reading.occupancy <= 10
    assert reading.energy_kw >= 0
    assert reading.temperature_c > 0

