def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_normal_reading(client):
    r = client.post("/reading", json={"sensor_id": "sensor_1", "temp_c": 70, "vibration": 10})
    assert r.status_code == 201
    assert r.json()["is_anomaly"] is False


def test_threshold_anomaly(client):
    r = client.post("/reading", json={"sensor_id": "sensor_1", "temp_c": 95, "vibration": 10})
    assert r.json()["is_anomaly"] is True
    assert len(client.get("/anomalies").json()) == 1


def test_invalid_reading(client):
    r = client.post("/reading", json={"sensor_id": "sensor_1", "temp_c": "hot", "vibration": 10})
    assert r.status_code == 422
