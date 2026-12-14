
import json
import joblib
import pandas as pd

from pathlib import Path
from sklearn.base import clone
from sklearn.model_selection import (
    train_test_split,
    StratifiedKFold,
    cross_validate
)
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report
)
from xgboost import XGBClassifier

from backend.ml.pipelines.preprocessing import build_preprocessor


BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BACKEND_DIR / "data" / "processed" / "customer_360.csv"
MODEL_DIR = BACKEND_DIR / "ml" / "models"
REPORT_DIR = BACKEND_DIR / "ml" / "reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42


df = pd.read_csv(DATA_PATH)

target = "churn"

features = [
    "age",
    "gender",
    "location",
    "monthly_income",
    "total_purchases",
    "last_purchase_date",
    "total_quantity",
    "high_priority_tickets"
]

missing_columns = [
    column for column in features + [target]
    if column not in df.columns
]

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

X = df[features].copy()
y = df[target].astype(int)

if y.nunique() != 2:
    raise ValueError("Churn target must contain exactly two classes.")

if y.value_counts().min() < 4:
    raise ValueError(
        "At least four records per churn class are required "
        "for stratified 3-fold cross-validation."
    )


X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=RANDOM_STATE,
    stratify=y
)


cv = StratifiedKFold(
    n_splits=3,
    shuffle=True,
    random_state=RANDOM_STATE
)


models = {
    "Logistic Regression": LogisticRegression(
        max_iter=1000,
        random_state=RANDOM_STATE
    ),

    "Decision Tree": DecisionTreeClassifier(
        max_depth=3,
        random_state=RANDOM_STATE
    ),

    "Random Forest": RandomForestClassifier(
        n_estimators=100,
        max_depth=3,
        random_state=RANDOM_STATE
    ),

    "XGBoost": XGBClassifier(
        n_estimators=50,
        max_depth=2,
        learning_rate=0.05,
        eval_metric="logloss",
        random_state=RANDOM_STATE
    )
}


results = {}

for name, model in models.items():

    pipeline = Pipeline([
        ("preprocessing", build_preprocessor()),
        ("model", clone(model))
    ])

    cv_scores = cross_validate(
        pipeline,
        X_train,
        y_train,
        cv=cv,
        scoring={
            "f1": "f1",
            "roc_auc": "roc_auc"
        },
        return_train_score=False,
        error_score="raise"
    )

    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_test)
    probabilities = pipeline.predict_proba(X_test)[:, 1]

    test_f1 = f1_score(
        y_test,
        predictions,
        zero_division=0
    )

    test_auc = roc_auc_score(
        y_test,
        probabilities
    )

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=[0, 1]
    )

    report = classification_report(
        y_test,
        predictions,
        labels=[0, 1],
        zero_division=0,
        output_dict=True
    )

    results[name] = {
        "cv_mean_f1": float(cv_scores["test_f1"].mean()),
        "cv_std_f1": float(cv_scores["test_f1"].std()),
        "cv_mean_roc_auc": float(cv_scores["test_roc_auc"].mean()),
        "cv_std_roc_auc": float(cv_scores["test_roc_auc"].std()),
        "test_f1": float(test_f1),
        "test_roc_auc": float(test_auc),
        "confusion_matrix": matrix.tolist(),
        "classification_report": report,
        "features": features
    }

    filename = name.lower().replace(" ", "_") + ".joblib"

    joblib.dump(
        pipeline,
        MODEL_DIR / filename
    )

    print("\nModel:", name)
    print("CV Mean F1:", round(cv_scores["test_f1"].mean(), 4))
    print("CV Mean ROC-AUC:", round(cv_scores["test_roc_auc"].mean(), 4))
    print("Test F1:", round(test_f1, 4))
    print("Test ROC-AUC:", round(test_auc, 4))
    print("Confusion Matrix:")
    print(matrix)


report_path = REPORT_DIR / "churn_model_comparison.json"

with open(report_path, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4)


csv_rows = []

for name, metrics in results.items():

    csv_rows.append({
        "model": name,
        "F1": metrics["test_f1"],
        "ROC-AUC": metrics["test_roc_auc"],
        "CV_Mean_F1": metrics["cv_mean_f1"],
        "CV_Mean_ROC_AUC": metrics["cv_mean_roc_auc"]
    })


pd.DataFrame(csv_rows).to_csv(
    REPORT_DIR / "churn_model_comparison.csv",
    index=False
)


print("\nChurn model training completed.")
print("Models saved:", MODEL_DIR)
print("JSON report saved:", report_path)
print("CSV report saved:", REPORT_DIR / "churn_model_comparison.csv")
