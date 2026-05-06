from smart_room_twin.api import app


def test_api_routes_are_registered():
    paths = {route.path for route in app.routes}

    assert "/state" in paths
    assert "/history" in paths
    assert "/health" in paths
    assert "/control" in paths
