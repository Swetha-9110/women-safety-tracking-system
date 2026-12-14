import pytest
from app import app, store


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_location_validation(client):
    assert client.post("/api/location", json={"user_id": "u1"}).status_code == 400
    assert client.post("/api/location", json={"user_id": "u1", "lat": 200, "lng": 0}).status_code == 400


def test_location_roundtrip(client):
    r = client.post("/api/location", json={"user_id": "u2", "lat": 16.5, "lng": 80.6})
    assert r.status_code == 200
    got = client.get("/api/location/u2").get_json()
    assert got["lat"] == 16.5 and got["lng"] == 80.6


def test_sos_dispatches_to_contacts(client):
    store.add_contact("u3", {"phone": "+910000000000", "push_token": None})
    r = client.post("/api/sos", json={"user_id": "u3"})
    assert r.status_code == 202
    body = r.get_json()
    assert body["results"][0]["channel"] == "sms"
    assert body["latency_seconds"] < 3
