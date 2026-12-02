from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pathlib import Path
from datetime import timedelta
import pandas as pd
import joblib

app = FastAPI(
    title="Electricity Consumption Forecasting API",
    description="Household electricity consumption forecasting",
    version="1.0.0"
)

DATA_PATH = Path("data/hourly_power_consumption.csv")
MODEL_PATH = Path("models/electricity_model.joblib")

# Load model
saved_data = joblib.load(MODEL_PATH)
model = saved_data["model"]
FEATURES = saved_data["features"]

# Load historical data
history = pd.read_csv(DATA_PATH)
history["Datetime"] = pd.to_datetime(history["Datetime"])
history = history.sort_values("Datetime").reset_index(drop=True)


class PredictionRequest(BaseModel):
    hour: int = Field(ge=0, le=23)
    day: int = Field(ge=1, le=31)
    day_of_week: int = Field(ge=0, le=6)
    month: int = Field(ge=1, le=12)
    lag_1: float = Field(ge=0)
    lag_2: float = Field(ge=0)
    lag_3: float = Field(ge=0)
    lag_24: float = Field(ge=0)
    lag_48: float = Field(ge=0)
    lag_168: float = Field(ge=0)
    rolling_mean_24: float = Field(ge=0)
    rolling_mean_168: float = Field(ge=0)


def build_features(values, timestamp):
    """Build model input from recent consumption history."""

    recent = values[-168:]

    return {
        "hour": timestamp.hour,
        "day": timestamp.day,
        "day_of_week": timestamp.day_of_week,
        "month": timestamp.month,
        "lag_1": values[-1],
        "lag_2": values[-2],
        "lag_3": values[-3],
        "lag_24": values[-24],
        "lag_48": values[-48],
        "lag_168": values[-168],
        "rolling_mean_24": sum(values[-24:]) / 24,
        "rolling_mean_168": sum(recent) / 168
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model_loaded": model is not None
    }


@app.post("/predict")
def predict(request: PredictionRequest):
    try:
        input_data = pd.DataFrame(
            [[getattr(request, feature) for feature in FEATURES]],
            columns=FEATURES
        )

        result = float(model.predict(input_data)[0])

        return {
            "predicted_global_active_power": round(result, 4),
            "unit": "kilowatts"
        }

    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/forecast")
def forecast():
    try:
        values = history["Global_active_power"].tolist()

        if len(values) < 168:
            raise HTTPException(
                status_code=400,
                detail="At least 168 historical hourly values are required"
            )

        last_timestamp = history["Datetime"].iloc[-1]
        results = []

        for step in range(1, 25):
            timestamp = last_timestamp + timedelta(hours=step)

            features = build_features(values, timestamp)

            input_data = pd.DataFrame(
                [[features[column] for column in FEATURES]],
                columns=FEATURES
            )

            prediction = float(model.predict(input_data)[0])
            prediction = max(0.0, prediction)

            values.append(prediction)

            results.append({
                "datetime": timestamp.isoformat(),
                "predicted_global_active_power": round(prediction, 4)
            })

        return {
            "forecast_hours": 24,
            "unit": "kilowatts",
            "forecast": results
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.get("/")
def home():
    return FileResponse("static/index.html")


app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)
