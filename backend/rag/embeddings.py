import hashlib
import math
import re

DIMENSION = 384


def generate_embedding(text):
    vector = [0.0] * DIMENSION
    tokens = re.findall(r"[a-zA-Z0-9]+", str(text).lower())

    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % DIMENSION
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign

    for first, second in zip(tokens, tokens[1:]):
        phrase = first + "_" + second
        digest = hashlib.sha256(phrase.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % DIMENSION
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign * 0.5

    magnitude = math.sqrt(sum(value * value for value in vector))

    if magnitude:
        vector = [value / magnitude for value in vector]

    return vector


def generate_embeddings(texts):
    return [generate_embedding(text) for text in texts]
