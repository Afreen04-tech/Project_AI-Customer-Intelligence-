
import json
import re
import pandas as pd
import torch
import torch.nn as nn

from pathlib import Path
from collections import Counter
from torch.utils.data import Dataset, DataLoader
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, f1_score, classification_report

BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BACKEND_DIR / "data" / "raw" / "support_tickets.csv"
MODEL_DIR = BACKEND_DIR / "ml" / "ticket_models"
REPORT_DIR = BACKEND_DIR / "ml" / "ticket_reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

torch.manual_seed(42)

print("Loading ticket dataset...")

df = pd.read_csv(DATA_PATH)
df = df.dropna(subset=["ticket_text", "category"]).copy()
df["ticket_text"] = df["ticket_text"].astype(str)

class_counts = df["category"].value_counts()
valid_classes = class_counts[class_counts >= 2].index
df = df[df["category"].isin(valid_classes)].copy()

if len(df) < 4 or df["category"].nunique() < 2:
    raise ValueError("Not enough ticket examples for training.")

encoder = LabelEncoder()
df["label"] = encoder.fit_transform(df["category"])

def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())

counter = Counter()

for text in df["ticket_text"]:
    counter.update(tokenize(text))

vocab = {"<PAD>": 0, "<UNK>": 1}

for word in counter:
    vocab[word] = len(vocab)

def encode_text(text, max_length=30):
    tokens = tokenize(text)
    ids = [vocab.get(word, 1) for word in tokens[:max_length]]
    ids += [0] * (max_length - len(ids))
    return ids

X = [encode_text(text) for text in df["ticket_text"]]
y = df["label"].tolist()

num_classes = len(encoder.classes_)

test_count = max(num_classes, round(len(df) * 0.5))

if test_count >= len(df):
    raise ValueError("Not enough samples for train/test split.")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=test_count,
    random_state=42,
    stratify=y
)

print("Categories:", encoder.classes_.tolist())
print("Training samples:", len(X_train))
print("Testing samples:", len(X_test))

class TicketDataset(Dataset):

    def __init__(self, features, labels):
        self.features = torch.tensor(features, dtype=torch.long)
        self.labels = torch.tensor(labels, dtype=torch.long)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):
        return self.features[index], self.labels[index]


train_dataset = TicketDataset(X_train, y_train)
test_dataset = TicketDataset(X_test, y_test)

train_loader = DataLoader(
    train_dataset,
    batch_size=2,
    shuffle=True
)

test_loader = DataLoader(
    test_dataset,
    batch_size=2
)

class TicketNeuralNetwork(nn.Module):

    def __init__(self, vocab_size, num_classes):
        super().__init__()

        self.embedding = nn.Embedding(
            vocab_size,
            32,
            padding_idx=0
        )

        self.network = nn.Sequential(
            nn.Linear(32, 64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, num_classes)
        )

    def forward(self, x):
        embedded = self.embedding(x)
        pooled = embedded.mean(dim=1)
        return self.network(pooled)


model = TicketNeuralNetwork(
    len(vocab),
    num_classes
)

criterion = nn.CrossEntropyLoss()

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.001
)

epochs = 20

print("\nStarting PyTorch training...")

for epoch in range(epochs):

    model.train()
    total_loss = 0

    for features, labels in train_loader:

        optimizer.zero_grad()

        outputs = model(features)
        loss = criterion(outputs, labels)

        loss.backward()
        optimizer.step()

        total_loss += loss.item()

    print(
        f"Epoch {epoch + 1}/{epochs} "
        f"| Loss: {total_loss:.4f}"
    )

model.eval()

all_predictions = []
all_labels = []

with torch.no_grad():

    for features, labels in test_loader:

        outputs = model(features)
        predictions = torch.argmax(outputs, dim=1)

        all_predictions.extend(predictions.tolist())
        all_labels.extend(labels.tolist())

accuracy = accuracy_score(all_labels, all_predictions)

weighted_f1 = f1_score(
    all_labels,
    all_predictions,
    average="weighted",
    zero_division=0
)

print("\nClassification Report:")

print(
    classification_report(
        all_labels,
        all_predictions,
        labels=list(range(num_classes)),
        target_names=encoder.classes_.tolist(),
        zero_division=0
    )
)

model_path = MODEL_DIR / "pytorch_ticket_model.pth"

torch.save(
    {
        "model_state_dict": model.state_dict(),
        "vocab": vocab,
        "classes": encoder.classes_.tolist()
    },
    model_path
)

report = {
    "model": "Custom PyTorch Neural Network",
    "accuracy": float(accuracy),
    "weighted_f1": float(weighted_f1),
    "training_samples": len(train_dataset),
    "testing_samples": len(test_dataset),
    "epochs": epochs,
    "vocabulary_size": len(vocab),
    "classes": encoder.classes_.tolist(),
    "note": "Small dataset; results are preliminary."
}

report_path = REPORT_DIR / "pytorch_report.json"

with open(report_path, "w") as file:
    json.dump(report, file, indent=4)

print("\nPyTorch training completed!")
print("Accuracy:", accuracy)
print("Weighted F1:", weighted_f1)
print("Model saved:", model_path)
print("Report saved:", report_path)
