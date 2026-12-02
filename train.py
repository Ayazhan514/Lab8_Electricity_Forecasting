import pandas as pd
import numpy as np
import joblib

from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

DATA_PATH = Path("data/hourly_power_consumption.csv")
MODEL_PATH = Path("models/electricity_model.joblib")


def create_features(df):
    """Create time-based and lag features."""

    df = df.copy()

    df["Datetime"] = pd.to_datetime(df["Datetime"])
    df = df.sort_values("Datetime")

    # Time features
    df["hour"] = df["Datetime"].dt.hour
    df["day"] = df["Datetime"].dt.day
    df["day_of_week"] = df["Datetime"].dt.dayofweek
    df["month"] = df["Datetime"].dt.month

    # Historical consumption features
    for lag in [1, 2, 3, 24, 48, 168]:
        df[f"lag_{lag}"] = df["Global_active_power"].shift(lag)

    # Rolling averages
    df["rolling_mean_24"] = (
        df["Global_active_power"].shift(1).rolling(24).mean()
    )

    df["rolling_mean_168"] = (
        df["Global_active_power"].shift(1).rolling(168).mean()
    )

    return df


def train_model():
    print("Loading processed dataset...")

    df = pd.read_csv(DATA_PATH)

    print("Creating features...")
    df = create_features(df)

    # Remove rows without historical features
    df = df.dropna().copy()

    feature_columns = [
        "hour",
        "day",
        "day_of_week",
        "month",
        "lag_1",
        "lag_2",
        "lag_3",
        "lag_24",
        "lag_48",
        "lag_168",
        "rolling_mean_24",
        "rolling_mean_168"
    ]

    X = df[feature_columns]
    y = df["Global_active_power"]

    # Chronological split: first 80% for training, last 20% for testing
    split_index = int(len(df) * 0.8)

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]

    y_train = y.iloc[:split_index]
    y_test = y.iloc[split_index:]

    print("\nTraining RandomForestRegressor...")

    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=15,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    # Predictions
    predictions = model.predict(X_test)

    # Evaluation
    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    r2 = r2_score(y_test, predictions)

    print("\nMODEL EVALUATION")
    print("-" * 50)
    print(f"MAE:  {mae:.4f}")
    print(f"RMSE: {rmse:.4f}")
    print(f"R2:   {r2:.4f}")

    # Save model and metadata
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        {
            "model": model,
            "features": feature_columns
        },
        MODEL_PATH
    )

    print(f"\nModel saved successfully: {MODEL_PATH}")


if __name__ == "__main__":
    train_model()
