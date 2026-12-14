
import json
import joblib
import pandas as pd

from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BACKEND_DIR / "data" / "processed" / "customer_360.csv"
MODEL_DIR = BACKEND_DIR / "ml" / "models"
REPORT_PATH = BACKEND_DIR / "ml" / "reports" / "segment_analysis.json"
SEGMENT_DATA_PATH = BACKEND_DIR / "data" / "processed" / "customer_segments.csv"

FEATURES = [
    "age",
    "monthly_income",
    "total_purchases",
    "total_transactions",
    "total_quantity",
    "total_revenue",
    "total_tickets"
]

df = pd.read_csv(DATA_PATH)

model = joblib.load(MODEL_DIR / "kmeans_model.joblib")
scaler = joblib.load(MODEL_DIR / "segmentation_scaler.joblib")

X = df[FEATURES].copy()
X_scaled = scaler.transform(X)

df["customer_segment"] = model.predict(X_scaled)

summary = df.groupby("customer_segment").agg(
    customer_count=("customer_id", "count"),
    average_age=("age", "mean"),
    average_income=("monthly_income", "mean"),
    average_purchases=("total_purchases", "mean"),
    average_revenue=("total_revenue", "mean"),
    average_tickets=("total_tickets", "mean")
).round(2)

SEGMENT_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(SEGMENT_DATA_PATH, index=False)

summary_dict = {
    str(segment): {
        key: float(value)
        for key, value in row.items()
    }
    for segment, row in summary.to_dict(orient="index").items()
}

with open(REPORT_PATH, "w") as file:
    json.dump(summary_dict, file, indent=4)

print("\nCustomer Segment Analysis")
print(summary)

print("\nDataset rows used:", len(df))
print("Segment dataset saved:", SEGMENT_DATA_PATH)
print("Segment analysis report saved:", REPORT_PATH)
