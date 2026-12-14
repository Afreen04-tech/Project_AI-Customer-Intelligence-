
from pathlib import Path
import shutil

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "backend" / "data" / "processed"

OUTPUT_FILE = PROCESSED_DIR / "customer_360.csv"
BACKUP_FILE = PROCESSED_DIR / "customer_360_original.csv"

CUSTOMER_COUNT = 500
RANDOM_STATE = 42


def sigmoid(values):
    return 1 / (1 + np.exp(-values))


def generate_customers():

    rng = np.random.default_rng(RANDOM_STATE)
    today = pd.Timestamp.today().normalize()

    age = rng.integers(21, 66, CUSTOMER_COUNT)

    gender = rng.choice(
        ["Female", "Male"],
        CUSTOMER_COUNT
    )

    location = rng.choice(
        ["Chennai", "Bangalore", "Coimbatore", "Madurai", "Trichy"],
        CUSTOMER_COUNT
    )

    monthly_income = rng.normal(
        45000,
        15000,
        CUSTOMER_COUNT
    ).clip(15000, 120000).round(0)

    total_purchases = rng.poisson(
        10,
        CUSTOMER_COUNT
    ).clip(0, 50)

    recency_days = rng.integers(
        0,
        366,
        CUSTOMER_COUNT
    )

    last_purchase_date = (
        today - pd.to_timedelta(recency_days, unit="D")
    )

    total_transactions = rng.poisson(
        np.maximum(total_purchases * 0.8, 1)
    )

    total_quantity = rng.poisson(
        np.maximum(total_purchases * 1.5, 1)
    )

    average_price = rng.uniform(
        300,
        2500,
        CUSTOMER_COUNT
    )

    total_revenue = (
        total_quantity * average_price
    ).round(2)

    total_tickets = rng.poisson(
        1.5,
        CUSTOMER_COUNT
    )

    high_priority_tickets = rng.binomial(
        total_tickets,
        0.25
    )

    noise = rng.normal(
        0,
        0.5,
        CUSTOMER_COUNT
    )

    churn_logit = (
        -2.0
        + 0.015 * (recency_days - 150)
        - 0.22 * (total_purchases - 10)
        + 0.55 * high_priority_tickets
        + noise
    )

    churn_probability = sigmoid(churn_logit)

    churn = rng.binomial(
        1,
        churn_probability
    )

    customers = pd.DataFrame({
        "customer_id": [
            f"CUST{i:04d}"
            for i in range(1, CUSTOMER_COUNT + 1)
        ],
        "age": age,
        "gender": gender,
        "location": location,
        "monthly_income": monthly_income,
        "total_purchases": total_purchases,
        "last_purchase_date": last_purchase_date,
        "churn": churn,
        "total_transactions": total_transactions,
        "total_quantity": total_quantity,
        "total_revenue": total_revenue,
        "total_tickets": total_tickets,
        "high_priority_tickets": high_priority_tickets
    })

    return customers


def main():

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if OUTPUT_FILE.exists() and not BACKUP_FILE.exists():
        shutil.copy2(
            OUTPUT_FILE,
            BACKUP_FILE
        )
        print("Original dataset backed up.")

    customers = generate_customers()

    customers.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nSynthetic dataset generated successfully!")
    print("Total rows:", len(customers))

    print("\nChurn distribution:")
    print(customers["churn"].value_counts())

    print("\nChurn percentage:")
    print(
        (customers["churn"].value_counts(normalize=True) * 100)
        .round(2)
    )

    print("\nMissing values:")
    print(customers.isnull().sum().sum())

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
