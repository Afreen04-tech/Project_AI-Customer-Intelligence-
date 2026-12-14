from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "backend" / "ml" / "models"

CHURN_FEATURES = [
    "age",
    "gender",
    "location",
    "monthly_income",
    "total_purchases",
    "last_purchase_date",
    "total_quantity",
    "high_priority_tickets",
]

REVENUE_FEATURES = [
    "age",
    "gender",
    "location",
    "monthly_income",
    "total_purchases",
    "last_purchase_date",
    "total_transactions",
    "total_quantity",
    "total_tickets",
    "high_priority_tickets",
]


@lru_cache(maxsize=10)
def load_model(filename):
    model_path = MODEL_DIR / filename

    if not model_path.exists():
        raise FileNotFoundError(
            f"Required model file not found: {model_path}"
        )

    return joblib.load(model_path)


def validate_input(data, required_features):
    if not isinstance(data, dict):
        raise ValueError("Prediction input must be a JSON object.")

    missing = [
        feature
        for feature in required_features
        if feature not in data or data[feature] is None
    ]

    if missing:
        raise ValueError(
            f"Missing required prediction inputs: {', '.join(missing)}"
        )

    return pd.DataFrame(
        [{feature: data[feature] for feature in required_features}]
    )


def predict_churn(data, model_name="random_forest"):
    allowed_models = {
        "logistic_regression",
        "decision_tree",
        "random_forest",
        "xgboost",
    }

    if model_name not in allowed_models:
        raise ValueError("Unsupported churn model.")

    model = load_model(f"{model_name}.joblib")
    features = validate_input(data, CHURN_FEATURES)

    prediction = int(model.predict(features)[0])

    probabilities = model.predict_proba(features)[0]
    churn_probability = float(probabilities[1])

    return {
        "prediction": "High churn risk" if prediction == 1 else "Low churn risk",
        "churn_label": prediction,
        "churn_probability": round(churn_probability, 4),
        "model": model_name,
        "disclaimer": "Model estimate based on the project's training data.",
    }


def predict_revenue(data, model_name="lasso_regression"):
    allowed_models = {
        "linear_regression",
        "ridge_regression",
        "lasso_regression",
    }

    if model_name not in allowed_models:
        raise ValueError("Unsupported revenue model.")

    model = load_model(f"{model_name}.joblib")
    features = validate_input(data, REVENUE_FEATURES)

    prediction = float(model.predict(features)[0])

    return {
        "predicted_revenue": round(prediction, 2),
        "model": model_name,
        "currency": "INR",
        "disclaimer": "Model estimate based on the project's training data.",
    }
