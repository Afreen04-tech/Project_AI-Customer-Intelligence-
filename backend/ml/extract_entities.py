
import json
import re
import spacy
import pandas as pd

from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BACKEND_DIR / "data" / "raw" / "support_tickets_expanded.csv"
REPORT_DIR = BACKEND_DIR / "ml" / "ticket_reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

nlp = spacy.load("en_core_web_sm")

df = pd.read_csv(DATA_PATH)

patterns = {
    "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    "PHONE": r"\b(?:\+?\d{1,3}[-.\s]?)?\d{10}\b",
    "MONEY": r"(?:₹|Rs\.?|INR|\$)\s?\d+(?:,\d{3})*(?:\.\d{1,2})?",
    "DATE": r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b",
    "ORDER_ID": r"\b(?:ORD|ORDER|INV|TXN)[-_]?\d{3,}\b"
}

results = []

for _, row in df.iterrows():

    text = str(row["ticket_text"])
    doc = nlp(text)

    entities = []

    for ent in doc.ents:
        entities.append({
            "text": ent.text,
            "label": ent.label_,
            "source": "spacy"
        })

    for label, pattern in patterns.items():

        matches = re.findall(pattern, text, flags=re.IGNORECASE)

        for match in matches:
            entities.append({
                "text": match,
                "label": label,
                "source": "regex"
            })

    unique_entities = []
    seen = set()

    for entity in entities:
        key = (entity["text"].lower(), entity["label"])

        if key not in seen:
            seen.add(key)
            unique_entities.append(entity)

    results.append({
        "ticket_id": row["ticket_id"],
        "ticket_text": text,
        "entities": unique_entities
    })

output_path = REPORT_DIR / "ticket_entities.json"

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4, ensure_ascii=False)

entity_count = sum(
    len(item["entities"]) for item in results
)

print("Entity extraction completed.")
print("Tickets processed:", len(results))
print("Entities extracted:", entity_count)
print("Report saved:", output_path)
