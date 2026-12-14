
import json
import pandas as pd
from pathlib import Path
from gensim.models import Word2Vec
from gensim.utils import simple_preprocess

BACKEND_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = BACKEND_DIR / "data" / "raw" / "support_tickets.csv"
REPORT_DIR = BACKEND_DIR / "ml" / "ticket_reports"
MODEL_DIR = BACKEND_DIR / "ml" / "ticket_models"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH)

sentences = [
    simple_preprocess(str(text))
    for text in df["ticket_text"].dropna()
]

model = Word2Vec(
    sentences=sentences,
    vector_size=50,
    window=3,
    min_count=1,
    workers=1,
    sg=1,
    epochs=100
)

word = "laptop"

if word in model.wv:
    similar_words = model.wv.most_similar(word, topn=5)
else:
    similar_words = []

print("Word:", word)
print("Similar words:", similar_words)
print("Vector size:", model.wv.vector_size)

model_path = MODEL_DIR / "word2vec.model"
model.save(str(model_path))

report = {
    "algorithm": "Word2Vec",
    "vector_size": model.wv.vector_size,
    "vocabulary_size": len(model.wv),
    "similar_words_to_laptop": [
        {"word": item[0], "similarity": float(item[1])}
        for item in similar_words
    ]
}

with open(REPORT_DIR / "word2vec_report.json", "w") as file:
    json.dump(report, file, indent=4)

print("\nWord2Vec training completed.")
print("Model saved:", model_path)
