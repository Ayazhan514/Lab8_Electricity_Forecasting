from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["model_loaded"] is True


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert "Electricity Consumption Forecasting" in response.text


def test_forecast_endpoint():
    response = client.get("/forecast")

    assert response.status_code == 200

    data = response.json()

    assert data["forecast_hours"] == 24
    assert len(data["forecast"]) == 24


def test_forecast_values_are_non_negative():
    response = client.get("/forecast")

    assert response.status_code == 200

    for item in response.json()["forecast"]:
        assert item["predicted_global_active_power"] >= 0


def test_predict_endpoint():
    payload = {
        "hour": 12,
        "day": 15,
        "day_of_week": 2,
        "month": 6,
        "lag_1": 1.2,
        "lag_2": 1.3,
        "lag_3": 1.1,
        "lag_24": 1.5,
        "lag_48": 1.4,
        "lag_168": 1.6,
        "rolling_mean_24": 1.3,
        "rolling_mean_168": 1.4
    }

    response = client.post("/predict", json=payload)

    assert response.status_code == 200
    assert response.json()["predicted_global_active_power"] >= 0


def test_predict_invalid_hour():
    payload = {
        "hour": 25,
        "day": 15,
        "day_of_week": 2,
        "month": 6,
        "lag_1": 1.2,
        "lag_2": 1.3,
        "lag_3": 1.1,
        "lag_24": 1.5,
        "lag_48": 1.4,
        "lag_168": 1.6,
        "rolling_mean_24": 1.3,
        "rolling_mean_168": 1.4
    }

    response = client.post("/predict", json=payload)

    assert response.status_code == 422


def test_predict_negative_consumption():
    payload = {
        "hour": 12,
        "day": 15,
        "day_of_week": 2,
        "month": 6,
        "lag_1": -1,
        "lag_2": 1.3,
        "lag_3": 1.1,
        "lag_24": 1.5,
        "lag_48": 1.4,
        "lag_168": 1.6,
        "rolling_mean_24": 1.3,
        "rolling_mean_168": 1.4
    }

    response = client.post("/predict", json=payload)

    assert response.status_code == 422
