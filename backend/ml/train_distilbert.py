
import json
import pandas as pd
import torch

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, f1_score, classification_report
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments
)

BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BACKEND_DIR / "data" / "raw" / "support_tickets_expanded.csv"
MODEL_DIR = BACKEND_DIR / "ml" / "ticket_models" / "distilbert"
REPORT_DIR = BACKEND_DIR / "ml" / "ticket_reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

torch.manual_seed(42)

print("Loading support ticket dataset...")

df = pd.read_csv(DATA_PATH)

df = df.dropna(subset=["ticket_text", "category"]).copy()
df["ticket_text"] = df["ticket_text"].astype(str)

class_counts = df["category"].value_counts()
valid_classes = class_counts[class_counts >= 2].index

df = df[df["category"].isin(valid_classes)].copy()

if df["category"].nunique() < 2:
    raise ValueError("At least two categories with two examples each are required.")

encoder = LabelEncoder()
df["label"] = encoder.fit_transform(df["category"])

num_classes = len(encoder.classes_)

print("Categories:", encoder.classes_.tolist())
print("Total samples:", len(df))

# Use a larger test set to ensure every class can be represented.
test_count = max(
    num_classes,
    round(len(df) * 0.5)
)

if test_count >= len(df):
    raise ValueError("Not enough samples for a separate training and test set.")

train_df, test_df = train_test_split(
    df,
    test_size=test_count,
    random_state=42,
    stratify=df["label"]
)

print("Training samples:", len(train_df))
print("Testing samples:", len(test_df))

MODEL_NAME = "distilbert-base-uncased"

print("\nLoading pretrained DistilBERT tokenizer...")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

class TicketDataset(torch.utils.data.Dataset):

    def __init__(self, texts, labels):
        self.encodings = tokenizer(
            texts,
            truncation=True,
            padding="max_length",
            max_length=128
        )
        self.labels = labels

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):
        item = {
            key: torch.tensor(value[index], dtype=torch.long)
            for key, value in self.encodings.items()
        }

        item["labels"] = torch.tensor(
            int(self.labels[index]),
            dtype=torch.long
        )

        return item


train_dataset = TicketDataset(
    train_df["ticket_text"].tolist(),
    train_df["label"].tolist()
)

test_dataset = TicketDataset(
    test_df["ticket_text"].tolist(),
    test_df["label"].tolist()
)

print("\nLoading pretrained DistilBERT model...")

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME,
    num_labels=num_classes,
    id2label={
        index: label
        for index, label in enumerate(encoder.classes_)
    },
    label2id={
        label: index
        for index, label in enumerate(encoder.classes_)
    }
)

def compute_metrics(prediction):

    predictions = prediction.predictions.argmax(axis=1)
    labels = prediction.label_ids

    return {
        "accuracy": accuracy_score(labels, predictions),
        "f1": f1_score(
            labels,
            predictions,
            average="weighted",
            zero_division=0
        )
    }


training_args = TrainingArguments(
    output_dir=str(MODEL_DIR / "checkpoints"),
    num_train_epochs=2,
    per_device_train_batch_size=2,
    per_device_eval_batch_size=2,
    learning_rate=2e-5,
    weight_decay=0.01,
    logging_steps=1,
    save_strategy="no",
    report_to="none",
    use_cpu=True,
    seed=42
)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=test_dataset,
    compute_metrics=compute_metrics
)

print("\nStarting DistilBERT training...")

trainer.train()

print("\nEvaluating model...")

results = trainer.evaluate()

predictions = trainer.predict(test_dataset)

predicted_labels = predictions.predictions.argmax(axis=1)
actual_labels = predictions.label_ids

class_report = classification_report(
    actual_labels,
    predicted_labels,
    labels=list(range(num_classes)),
    target_names=encoder.classes_.tolist(),
    output_dict=True,
    zero_division=0
)

print("\nClassification Report:")
print(
    classification_report(
        actual_labels,
        predicted_labels,
        labels=list(range(num_classes)),
        target_names=encoder.classes_.tolist(),
        zero_division=0
    )
)

print("\nSaving model...")

trainer.save_model(str(MODEL_DIR))
tokenizer.save_pretrained(str(MODEL_DIR))

report = {
    "model": MODEL_NAME,
    "task": "support_ticket_category_classification",
    "classes": encoder.classes_.tolist(),
    "accuracy": float(results["eval_accuracy"]),
    "weighted_f1": float(results["eval_f1"]),
    "training_samples": len(train_dataset),
    "testing_samples": len(test_dataset),
    "epochs": 2,
    "classification_report": class_report,
    "note": "Small dataset; results are preliminary and not production-ready."
}

REPORT_PATH = REPORT_DIR / "distilbert_report.json"

with open(REPORT_PATH, "w") as file:
    json.dump(report, file, indent=4)

print("\nDistilBERT training completed successfully!")
print("Accuracy:", report["accuracy"])
print("Weighted F1:", report["weighted_f1"])
print("Model saved:", MODEL_DIR)
print("Report saved:", REPORT_PATH)
