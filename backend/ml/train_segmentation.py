
import json
import joblib
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path
from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BACKEND_DIR / "data" / "processed" / "customer_360.csv"
MODEL_DIR = BACKEND_DIR / "ml" / "models"
REPORT_DIR = BACKEND_DIR / "ml" / "reports"
CHART_DIR = REPORT_DIR / "figures"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)
CHART_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

df = pd.read_csv(DATA_PATH)

features = [
    "age",
    "monthly_income",
    "total_purchases",
    "total_transactions",
    "total_quantity",
    "total_revenue",
    "total_tickets"
]

missing_columns = [
    column for column in features
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

X = df[features].apply(
    pd.to_numeric,
    errors="coerce"
)

imputer = SimpleImputer(strategy="median")
X_imputed = imputer.fit_transform(X)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_imputed)

scores = {}

for k in range(2, 6):

    model = KMeans(
        n_clusters=k,
        random_state=RANDOM_STATE,
        n_init=10
    )

    labels = model.fit_predict(X_scaled)

    inertia = model.inertia_
    silhouette = silhouette_score(X_scaled, labels)

    scores[str(k)] = {
        "inertia": float(inertia),
        "silhouette_score": float(silhouette)
    }

    print(
        f"K={k} | "
        f"Inertia={inertia:.4f} | "
        f"Silhouette Score={silhouette:.4f}"
    )

best_k = max(
    scores,
    key=lambda k: scores[k]["silhouette_score"]
)

final_model = KMeans(
    n_clusters=int(best_k),
    random_state=RANDOM_STATE,
    n_init=10
)

labels = final_model.fit_predict(X_scaled)

df["customer_segment"] = labels

joblib.dump(
    imputer,
    MODEL_DIR / "segmentation_imputer.joblib"
)

joblib.dump(
    scaler,
    MODEL_DIR / "segmentation_scaler.joblib"
)

joblib.dump(
    final_model,
    MODEL_DIR / "kmeans_model.joblib"
)

df.to_csv(
    BACKEND_DIR / "data" / "processed" / "customer_segments.csv",
    index=False
)

cluster_distribution = {
    str(key): int(value)
    for key, value in df["customer_segment"]
    .value_counts()
    .sort_index()
    .items()
}

report = {
    "dataset_rows": int(len(df)),
    "features": features,
    "cluster_scores": scores,
    "selected_k": int(best_k),
    "final_silhouette_score": float(
        silhouette_score(X_scaled, labels)
    ),
    "cluster_distribution": cluster_distribution
}

with open(
    REPORT_DIR / "segmentation_report.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=4)


# Elbow chart

plt.figure(figsize=(8, 5))

plt.plot(
    [int(k) for k in scores],
    [scores[k]["inertia"] for k in scores],
    marker="o",
    linewidth=2,
    color="#3457A5"
)

plt.title("K-Means Elbow Analysis", fontsize=15, fontweight="bold")
plt.xlabel("Number of Clusters (K)")
plt.ylabel("Inertia")
plt.grid(alpha=0.2)

plt.tight_layout()
plt.savefig(
    CHART_DIR / "09_kmeans_elbow.png",
    dpi=180,
    bbox_inches="tight"
)
plt.close()


# Silhouette chart

plt.figure(figsize=(8, 5))

plt.plot(
    [int(k) for k in scores],
    [scores[k]["silhouette_score"] for k in scores],
    marker="o",
    linewidth=2,
    color="#A7DCC5"
)

plt.title("K-Means Silhouette Analysis", fontsize=15, fontweight="bold")
plt.xlabel("Number of Clusters (K)")
plt.ylabel("Silhouette Score")
plt.grid(alpha=0.2)

plt.tight_layout()
plt.savefig(
    CHART_DIR / "10_kmeans_silhouette.png",
    dpi=180,
    bbox_inches="tight"
)
plt.close()


print("\nSelected number of clusters:", best_k)

print("\nCustomer distribution:")
print(
    df["customer_segment"]
    .value_counts()
    .sort_index()
)

print("\nFinal silhouette score:", round(
    report["final_silhouette_score"], 4
))

print("\nSegmentation completed successfully.")
print("Dataset rows:", len(df))
print("Models saved:", MODEL_DIR)
print("Report saved:", REPORT_DIR)
