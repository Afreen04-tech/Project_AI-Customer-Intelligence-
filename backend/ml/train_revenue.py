
import json
import joblib
import pandas as pd

from pathlib import Path
from sklearn.model_selection import train_test_split, GridSearchCV, KFold
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from backend.ml.pipelines.preprocessing import build_preprocessor


BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BACKEND_DIR / "data" / "processed" / "customer_360.csv"
MODEL_DIR = BACKEND_DIR / "ml" / "models"
REPORT_DIR = BACKEND_DIR / "ml" / "reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH)

print("\nRevenue training dataset rows:", len(df))
print("Dataset columns:", list(df.columns))

target = "total_revenue"

features = [
    "age",
    "gender",
    "location",
    "monthly_income",
    "total_purchases",
    "last_purchase_date",
    "total_transactions",
    "total_quantity",
    "total_tickets",
    "high_priority_tickets"
]

missing_columns = [
    column for column in features + [target]
    if column not in df.columns
]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

X = df[features]
y = df[target]

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42
)

print("Training rows:", len(X_train))
print("Testing rows:", len(X_test))

cv = KFold(
    n_splits=3,
    shuffle=True,
    random_state=42
)

models = {
    "Linear Regression": (
        LinearRegression(),
        {}
    ),
    "Ridge Regression": (
        Ridge(),
        {"model__alpha": [0.01, 0.1, 1.0, 10.0, 100.0]}
    ),
    "Lasso Regression": (
        Lasso(max_iter=20000),
        {"model__alpha": [0.01, 0.1, 1.0, 10.0, 100.0]}
    )
}

results = {}

for name, (model, parameters) in models.items():

    pipeline = Pipeline([
        ("preprocessing", build_preprocessor()),
        ("model", model)
    ])

    if parameters:
        search = GridSearchCV(
            pipeline,
            parameters,
            cv=cv,
            scoring="neg_mean_absolute_error",
            n_jobs=-1
        )

        search.fit(X_train, y_train)

        best_pipeline = search.best_estimator_
        best_params = search.best_params_
        cv_mae = float(-search.best_score_)

    else:
        best_pipeline = pipeline
        best_pipeline.fit(X_train, y_train)
        best_params = {}
        cv_mae = None

    predictions = best_pipeline.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    rmse = mean_squared_error(y_test, predictions) ** 0.5
    r2 = r2_score(y_test, predictions)

    results[name] = {
        "MAE": float(mae),
        "RMSE": float(rmse),
        "R2": float(r2),
        "best_parameters": best_params,
        "cross_validation_MAE": cv_mae
    }

    filename = name.lower().replace(" ", "_") + ".joblib"

    joblib.dump(
        best_pipeline,
        MODEL_DIR / filename
    )

    print("\nModel:", name)
    print("MAE:", round(mae, 2))
    print("RMSE:", round(rmse, 2))
    print("R2:", round(r2, 4))
    print("Best parameters:", best_params)
    print("Cross-validation MAE:", cv_mae)

report_path = REPORT_DIR / "revenue_model_comparison.json"

with report_path.open("w", encoding="utf-8") as file:
    json.dump(results, file, indent=4)

print("\nRevenue tuning completed.")
print("Dataset rows used:", len(df))
print("Models saved:", MODEL_DIR)
print("Comparison report:", report_path)
