
import json
import joblib
import pandas as pd

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report
)

BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BACKEND_DIR / "data" / "raw" / "support_tickets_expanded.csv"
MODEL_DIR = BACKEND_DIR / "ml" / "ticket_models"
REPORT_DIR = BACKEND_DIR / "ml" / "ticket_reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH)

df["ticket_text"] = df["ticket_text"].fillna("").astype(str)

targets = ["category", "priority", "sentiment"]

results = {}

for target in targets:

    print(f"\nTraining model for: {target}")

    X = df["ticket_text"]
    y = df[target]

    if y.nunique() < 2 or y.value_counts().min() < 2:
        print(f"Skipping {target}: insufficient examples per class.")
        continue

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    pipeline = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                max_features=3000
            )
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced"
            )
        )
    ])

    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)

    f1 = f1_score(
        y_test,
        predictions,
        average="weighted",
        zero_division=0
    )

    report = classification_report(
        y_test,
        predictions,
        zero_division=0,
        output_dict=True
    )

    results[target] = {
        "model": "TF-IDF + Logistic Regression",
        "accuracy": float(accuracy),
        "weighted_f1": float(f1),
        "classification_report": report
    }

    joblib.dump(
        pipeline,
        MODEL_DIR / f"{target}_classifier.joblib"
    )

    print("Model: TF-IDF + Logistic Regression")
    print("Accuracy:", round(accuracy, 4))
    print("Weighted F1:", round(f1, 4))

with open(
    REPORT_DIR / "ticket_classification_report.json",
    "w"
) as file:
    json.dump(results, file, indent=4)

print("\nTicket classification completed.")
print("Models saved:", MODEL_DIR)
print("Report saved:", REPORT_DIR)
