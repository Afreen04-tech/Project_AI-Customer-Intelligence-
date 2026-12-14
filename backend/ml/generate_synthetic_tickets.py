
import pandas as pd
import random

from pathlib import Path
from datetime import date, timedelta


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

ORIGINAL = RAW / "support_tickets.csv"
OUTPUT = RAW / "support_tickets_expanded.csv"

random.seed(42)

templates = {
    "Technical": [
        "My {product} is not working properly",
        "I cannot turn on my {product}",
        "The {product} keeps showing an error",
        "Please help me fix my {product}",
        "My {product} stopped working after the update"
    ],
    "Delivery": [
        "My order delivery is delayed",
        "I have not received my order yet",
        "My package has not arrived",
        "The delivery status has not changed",
        "Please check the status of my shipment"
    ],
    "Returns": [
        "I want to return my {product}",
        "I received a damaged {product}",
        "Please arrange a replacement for my {product}",
        "The {product} is different from what I ordered",
        "I need help with the return process"
    ],
    "Refund": [
        "My refund has not been processed",
        "I am waiting for my refund",
        "The refund amount is missing from my account",
        "Please check my refund status",
        "I have not received the refunded amount"
    ],
    "Account": [
        "I cannot log in to my account",
        "Please help me update my account details",
        "I forgot my account password",
        "My account is locked",
        "I need help changing my registered email"
    ],
    "Billing": [
        "Please explain the amount on my invoice",
        "There is an incorrect charge on my bill",
        "I need a copy of my invoice",
        "My invoice amount seems incorrect",
        "Please clarify my billing details"
    ],
    "Payment": [
        "My payment failed during checkout",
        "The payment was deducted but the order failed",
        "I cannot complete my online payment",
        "My transaction is still pending",
        "Please check my payment status"
    ],
    "General": [
        "I need general information about your service",
        "Thank you for your support",
        "Please explain how your service works",
        "I have a question about your products",
        "I appreciate your quick assistance"
    ]
}

products = [
    "laptop",
    "mobile",
    "headphones",
    "keyboard",
    "tablet"
]

sentiments = {
    "Negative": [
        "This is very frustrating.",
        "I am disappointed with this issue.",
        "Please resolve this problem urgently."
    ],
    "Neutral": [
        "Please provide an update.",
        "Kindly help me with this request.",
        "I would like more information."
    ],
    "Positive": [
        "Thank you for your excellent support.",
        "I appreciate your assistance.",
        "Your service has been helpful."
    ]
}

priority_text = {
    "High": "This is urgent and needs immediate attention.",
    "Medium": "Please resolve this as soon as possible.",
    "Low": "Please assist me when convenient."
}

rows = []

start_date = date(2026, 1, 1)

categories = list(templates.keys())
priorities = ["High", "Medium", "Low"]
sentiment_labels = ["Negative", "Neutral", "Positive"]

for i in range(600):

    category = categories[i % len(categories)]
    priority = priorities[i % len(priorities)]
    sentiment = sentiment_labels[i % len(sentiment_labels)]

    base = random.choice(templates[category])
    product = random.choice(products)

    ticket_text = (
        base.format(product=product)
        + ". "
        + priority_text[priority]
        + " "
        + random.choice(sentiments[sentiment])
    )

    created = start_date + timedelta(days=i % 340)

    rows.append({
        "ticket_id": f"SYN{i + 1:04d}",
        "customer_id": f"SCUST{i % 500 + 1:04d}",
        "ticket_text": ticket_text,
        "category": category,
        "priority": priority,
        "sentiment": sentiment,
        "status": random.choice(["Open", "Pending", "Closed"]),
        "created_date": created.isoformat(),
        "data_source": "synthetic"
    })


synthetic = pd.DataFrame(rows)

if not ORIGINAL.exists():
    raise FileNotFoundError(
        f"Original ticket dataset not found: {ORIGINAL}"
    )

original = pd.read_csv(ORIGINAL)
original["data_source"] = "original"

combined = pd.concat(
    [original, synthetic],
    ignore_index=True
)

combined.to_csv(OUTPUT, index=False)

print("Synthetic ticket generation completed.")
print("Original tickets:", len(original))
print("Synthetic tickets:", len(synthetic))
print("Total tickets:", len(combined))
print("Dataset saved:", OUTPUT)

print("\nCategory distribution:")
print(combined["category"].value_counts())

print("\nData source distribution:")
print(combined["data_source"].value_counts())
