
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "backend" / "ml" / "reports"


def load_json(filename):
    with open(REPORTS / filename, encoding="utf-8") as file:
        return json.load(file)


def main():
    revenue = load_json("revenue_model_comparison.json")
    churn = load_json("churn_model_comparison.json")
    segmentation = load_json("segmentation_report.json")
    segment_analysis = load_json("segment_analysis.json")

    customer_count = sum(
        item["customer_count"]
        for item in segment_analysis.values()
    )

    best_revenue = min(
        revenue,
        key=lambda model: revenue[model]["MAE"]
    )

    best_churn = max(
        churn,
        key=lambda model: churn[model]["test_f1"]
    )

    summary = {
        "project": "NexaOps AI",
        "module": "Customer Intelligence - Machine Learning",
        "dataset": {
            "total_customers": int(customer_count),
            "source": "customer_360.csv"
        },
        "revenue_prediction": {
            "best_model": best_revenue,
            "metrics": revenue[best_revenue],
            "all_models": revenue
        },
        "churn_prediction": {
            "best_model": best_churn,
            "metrics": churn[best_churn],
            "all_models": churn
        },
        "customer_segmentation": {
            "selected_clusters": segmentation["selected_k"],
            "cluster_scores": segmentation["cluster_scores"],
            "cluster_distribution": segmentation["cluster_distribution"],
            "segment_profiles": segment_analysis
        },
        "limitations": [
            "The dataset contains 500 synthetic customers.",
            "Model performance must be validated on real-world customer data.",
            "Synthetic data performance may not represent production performance.",
            "Churn model performance should be evaluated using additional independent data.",
            "Revenue predictions have limited explanatory performance and may benefit from additional features."
        ]
    }

    output = REPORTS / "ml_summary.json"

    with open(output, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    print("\nConsolidated ML report generated successfully.")
    print("Dataset customers:", customer_count)
    print("Best Revenue Model:", best_revenue)
    print("Best Revenue R2:", revenue[best_revenue]["R2"])
    print("Best Churn Model:", best_churn)
    print("Best Churn F1:", churn[best_churn]["test_f1"])
    print("Selected Clusters:", segmentation["selected_k"])
    print("Saved:", output)


if __name__ == "__main__":
    main()
