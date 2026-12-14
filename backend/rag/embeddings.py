MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None

def get_model():
    global _model

    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME)

    return _model

def generate_embedding(text):
    model = get_model()
    embedding = model.encode(
        text,
        normalize_embeddings=True,
        convert_to_numpy=True
    )
    return embedding.tolist()

def generate_embeddings(texts):
    model = get_model()
    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    )
    return embeddings.tolist()
