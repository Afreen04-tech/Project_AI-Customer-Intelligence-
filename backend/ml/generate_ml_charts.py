
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "backend" / "ml" / "reports"
CHARTS = REPORTS / "figures"

CHARTS.mkdir(parents=True, exist_ok=True)

GREEN = "#A7DCC5"
BLUE = "#3457A5"
NAVY = "#172B4D"
GREY = "#64748B"

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#DCE5E9",
    "axes.labelcolor": NAVY,
    "text.color": NAVY,
    "xtick.color": GREY,
    "ytick.color": GREY,
    "font.family": "DejaVu Sans",
    "font.size": 10
})


def load_report(filename):
    report_path = REPORTS / filename

    if not report_path.exists():
        raise FileNotFoundError(
            f"Report not found: {report_path}. "
            "Run the corresponding training script first."
        )

    with open(report_path, encoding="utf-8") as file:
        return json.load(file)


def save_chart(filename):
    plt.tight_layout()
    plt.savefig(
        CHARTS / filename,
        dpi=180,
        bbox_inches="tight",
        facecolor="white"
    )
    plt.close()


def revenue_chart():
    report = load_report("revenue_model_comparison.json")

    models = list(report.keys())
    mae = [report[model]["MAE"] for model in models]

    plt.figure(figsize=(9, 5))

    bars = plt.bar(
        models,
        mae,
        color=[BLUE, GREEN, BLUE][:len(models)],
        width=0.55
    )

    plt.title(
        "Revenue Model Comparison",
        fontsize=16,
        fontweight="bold",
        pad=18
    )
    plt.ylabel("Mean Absolute Error (MAE)")
    plt.grid(axis="y", alpha=0.18)
    plt.gca().set_axisbelow(True)

    for bar, value in zip(bars, mae):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:,.0f}",
            ha="center",
            va="bottom",
            fontweight="bold"
        )

    save_chart("06_revenue_model_comparison.png")


def churn_chart():
    report = load_report("churn_model_comparison.json")

    models = list(report.keys())

    # Correct key from the latest churn training report
    scores = [
        report[model]["test_f1"]
        for model in models
    ]

    colors = [
        GREEN if score == max(scores) else BLUE
        for score in scores
    ]

    plt.figure(figsize=(9, 5))

    bars = plt.bar(
        models,
        scores,
        color=colors,
        width=0.55
    )

    plt.title(
        "Churn Model F1-Score Comparison",
        fontsize=16,
        fontweight="bold",
        pad=18
    )

    plt.ylabel("Test F1 Score")
    plt.ylim(0, 1.0)
    plt.grid(axis="y", alpha=0.18)
    plt.gca().set_axisbelow(True)

    for bar, value in zip(bars, scores):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.025,
            f"{value:.2f}",
            ha="center",
            fontweight="bold"
        )

    plt.figtext(
        0.5,
        0.01,
        "Evaluation on a synthetic customer dataset",
        ha="center",
        fontsize=8,
        color=GREY
    )

    save_chart("07_churn_model_comparison.png")


def segmentation_chart():
    report = load_report("segmentation_report.json")

    distribution = report["cluster_distribution"]

    labels = [
        f"Cluster {cluster}"
        for cluster in distribution
    ]

    values = list(distribution.values())

    colors = [
        BLUE if index % 2 == 0 else GREEN
        for index in range(len(values))
    ]

    plt.figure(figsize=(7, 5))

    bars = plt.bar(
        labels,
        values,
        color=colors,
        width=0.5
    )

    plt.title(
        "Customer Segment Distribution",
        fontsize=16,
        fontweight="bold",
        pad=18
    )

    plt.ylabel("Number of Customers")
    plt.grid(axis="y", alpha=0.18)
    plt.gca().set_axisbelow(True)

    for bar, value in zip(bars, values):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            str(value),
            ha="center",
            va="bottom",
            fontweight="bold"
        )

    save_chart("08_customer_segment_distribution.png")


def main():
    print("Generating ML visualizations...")

    revenue_chart()
    print("Revenue chart generated.")

    churn_chart()
    print("Churn chart generated.")

    segmentation_chart()
    print("Segmentation chart generated.")

    print("\nML charts generated successfully.")

    for chart in sorted(CHARTS.glob("*.png")):
        print(
            f"{chart.name} | "
            f"{chart.stat().st_size:,} bytes"
        )


if __name__ == "__main__":
    main()
