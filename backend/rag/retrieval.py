import re
from difflib import SequenceMatcher
import re

from rank_bm25 import BM25Okapi
from pgvector import Vector

from backend.rag.database import get_connection
from backend.rag.embeddings import generate_embedding


STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "what", "who",
    "which", "where", "when", "why", "how", "do", "does", "did",
    "has", "have", "had", "and", "or", "but", "to", "of", "in",
    "on", "at", "by", "for", "from", "with", "about", "into",
    "this", "that", "these", "those", "it", "its", "be", "been",
    "being", "can", "could", "would", "should", "please", "show",
    "find", "tell", "me", "my", "your", "their", "customer",
    "customers", "common", "reported", "report", "details"
}


def tokenize(text):
    tokens = re.findall(r"[a-zA-Z0-9]+", str(text).lower())
    return [token for token in tokens if token not in STOP_WORDS]


def split_customer_records(content):
    content = str(content or "").strip()

    parts = re.split(
        r"(?=Customer\s*Name\s*:)",
        content,
        flags=re.IGNORECASE
    )

    return [part.strip() for part in parts if part.strip()]


def make_result(row, content=None):
    return {
        "document_id": row[0],
        "source_file": row[1],
        "page_number": row[2],
        "section": row[3],
        "document_date": row[4],
        "chunk_index": row[5],
        "content": content if content is not None else row[6],
        "rrf_score": 1.0
    }


def vector_search(query, limit=10):
    embedding = Vector(generate_embedding(query))

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT document_id, source_file, page_number, section,
                   document_date, chunk_index, content,
                   embedding <=> %s AS distance
            FROM rag_documents
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (embedding, embedding, limit)
        ).fetchall()

    return [
        {
            **make_result(row),
            "vector_distance": float(row[7])
        }
        for row in rows
    ]


def keyword_search(query, limit=10):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT document_id, source_file, page_number, section,
                   document_date, chunk_index, content
            FROM rag_documents
            """
        ).fetchall()

    if not rows:
        return []

    corpus = [tokenize(row[6]) for row in rows]
    query_tokens = tokenize(query)

    if not query_tokens or not any(corpus):
        return []

    bm25 = BM25Okapi(corpus)
    scores = bm25.get_scores(query_tokens)

    ranked_indices = sorted(
        range(len(rows)),
        key=lambda index: scores[index],
        reverse=True
    )

    results = []

    for index in ranked_indices:
        if scores[index] <= 0:
            continue

        result = make_result(rows[index])
        result["bm25_score"] = float(scores[index])
        results.append(result)

        if len(results) >= limit:
            break

    return results


def hybrid_search(query, limit=5, candidate_limit=100):
    if not query or not query.strip():
        return []

    vector_results = vector_search(query, candidate_limit)
    keyword_results = keyword_search(query, candidate_limit)

    combined = {}

    for rank, result in enumerate(vector_results, start=1):
        key = (
            str(result["document_id"]),
            result["page_number"],
            result["chunk_index"]
        )
        combined[key] = {
            **result,
            "rrf_score": 1.0 / (60 + rank)
        }

    for rank, result in enumerate(keyword_results, start=1):
        key = (
            str(result["document_id"]),
            result["page_number"],
            result["chunk_index"]
        )

        if key in combined:
            combined[key]["rrf_score"] += 1.0 / (60 + rank)
            combined[key]["bm25_score"] = result["bm25_score"]
        else:
            combined[key] = {
                **result,
                "rrf_score": 1.0 / (60 + rank)
            }

    results = sorted(
        combined.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    unique_results = []
    seen = set()

    for item in results:
        normalized = " ".join(
            str(item["content"]).lower().split()
        )
        if normalized in seen:
            continue

        seen.add(normalized)
        unique_results.append(item)

    issue_query = re.search(
        r"\b(problem|problems|issue|issues|complaint|complaints|"
        r"failure|failures|failed|delay|delayed|damage|damaged|"
        r"refund|broken|faulty|not\s+working|replacement|replace|repair|exchange)\b",
        query,
        re.IGNORECASE
    )

    if issue_query:
        evidence_pattern = re.compile(
            r"\b(complaint|complaints|issue|issues|problem|problems|"
            r"failed|failure|failures|delayed|delay|damaged|damage|"
            r"refund|broken|faulty|not\s+working|replacement|"
            r"enquiry|enquiries|unsuccessful|unable|missing|incorrect)\b",
            re.IGNORECASE
        )

        category_patterns = []

        if re.search(r"\b(payment|billing|charge|transaction)\b", query, re.IGNORECASE):
            category_patterns.append(
                re.compile(r"\b(payment|billing|charge|transaction)\b", re.IGNORECASE)
            )

        if re.search(r"\b(delivery|shipping|shipment|dispatch|order)\b", query, re.IGNORECASE):
            category_patterns.append(
                re.compile(r"\b(delivery|shipping|shipment|dispatch|order)\b", re.IGNORECASE)
            )

        if re.search(r"\b(replacement|replace|repair|exchange)\b", query, re.IGNORECASE):
            category_patterns.append(
                re.compile(r"\b(replacement|replace|repair|exchange)\b", re.IGNORECASE)
            )

        filtered = []
        seen_segments = set()

        for item in unique_results:
            content = str(item.get("content", ""))
            segments = split_customer_records(content)

            for segment in segments:
                segment = segment.strip()

                if not segment or not evidence_pattern.search(segment):
                    continue

                if category_patterns and not any(
                    pattern.search(segment)
                    for pattern in category_patterns
                ):
                    continue

                normalized = " ".join(segment.lower().split())
                key = (str(item.get("source_file")), normalized)

                if key in seen_segments:
                    continue

                seen_segments.add(key)
                filtered.append({
                    **item,
                    "content": segment
                })

        unique_results = filtered

    return unique_results[:max(1, min(int(limit), 20))]



def find_customer_id(question):
    match = re.search(
        r"\bCUST\d+\b",
        question,
        re.IGNORECASE
    )

    return match.group(0).upper() if match else None


def customer_id_search(customer_id):
    if not customer_id:
        return []

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT document_id, source_file, page_number, section,
                   document_date, chunk_index, content
            FROM rag_documents
            WHERE content ILIKE %s
            ORDER BY document_date DESC NULLS LAST
            """,
            (f"%{customer_id}%",)
        ).fetchall()

    pattern = re.compile(
        rf"(?<![A-Z0-9]){re.escape(customer_id)}(?![A-Z0-9])",
        re.IGNORECASE
    )

    results = []

    for row in rows:
        for segment in split_customer_records(row[6]):
            if pattern.search(segment):
                results.append(make_result(row, segment))

    return results


def customer_search(customer_name):
    if not customer_name or not customer_name.strip():
        return []

    name_pattern = re.compile(
        rf"(?<!\w){re.escape(customer_name.strip())}(?!\w)",
        re.IGNORECASE
    )

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT document_id, source_file, page_number, section,
                   document_date, chunk_index, content
            FROM rag_documents
            WHERE content ILIKE %s
            ORDER BY document_date DESC NULLS LAST
            """,
            (f"%{customer_name.strip()}%",)
        ).fetchall()

    results = []

    for row in rows:
        for segment in split_customer_records(row[6]):
            if name_pattern.search(segment):
                results.append(make_result(row, segment))

    return results


def find_customer_name(question):
    matches = find_customer_names_in_question(question)
    return max(matches, key=len) if matches else None


def find_customer_names_in_question(question):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT content
            FROM rag_documents
            WHERE content ILIKE '%Customer Name:%'
            """
        ).fetchall()

    names = set()

    for row in rows:
        for segment in split_customer_records(row[0]):
            match = re.search(
                r"Customer\s*Name\s*:\s*(.+?)(?=\s+(?:Customer\s*Email|Customer\s*ID|Email|Phone|Date|Product|Purchase\s*Amount|Amount|Issue)\s*:|$)",
                segment,
                re.IGNORECASE
            )
            if match:
                name = match.group(1).strip()
                if name:
                    names.add(name)

    exact_matches = [
        name for name in names
        if re.search(
            rf"(?<!\w){re.escape(name)}(?!\w)",
            question,
            re.IGNORECASE
        )
    ]

    if exact_matches:
        longest = max(len(name) for name in exact_matches)
        return [
            name for name in exact_matches
            if len(name) == longest
        ]

    stop_words = {
        "who", "what", "which", "where", "when", "does", "did",
        "the", "and", "for", "from", "with", "about", "customer",
        "customers", "details", "information", "show", "find",
        "search", "please", "purchase", "amount", "refund",
        "wants", "requested", "complaint", "document"
    }

    question_tokens = [
        token.lower()
        for token in re.findall(r"[a-zA-Z]+", question)
        if len(token) >= 3 and token.lower() not in stop_words
    ]

    fuzzy_matches = []

    for name in names:
        name_tokens = name.lower().split()
        matched_scores = []

        for name_token in name_tokens:
            scores = [
                SequenceMatcher(None, token, name_token).ratio()
                for token in question_tokens
                if len(token) >= 3 and len(name_token) >= 3
            ]

            best = max(scores, default=0)

            if best >= 0.84:
                matched_scores.append(best)

        coverage = len(matched_scores) / max(len(name_tokens), 1)

        if coverage >= 0.75 and matched_scores:
            average = sum(matched_scores) / len(matched_scores)
            score = 0.7 * average + 0.3 * coverage
            fuzzy_matches.append((name, score))

    if fuzzy_matches:
        fuzzy_matches.sort(key=lambda item: item[1], reverse=True)
        best_score = fuzzy_matches[0][1]

        return [
            name for name, score in fuzzy_matches
            if best_score - score <= 0.03
        ]

    question_tokens = set(question_tokens)

    first_name_matches = [
        name for name in names
        if name.split() and name.split()[0].lower() in question_tokens
    ]

    return sorted(first_name_matches)


def product_search(product_name):
    if not product_name or not product_name.strip():
        return []

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT document_id, source_file, page_number, section,
                   document_date, chunk_index, content
            FROM rag_documents
            WHERE content ILIKE %s
            ORDER BY document_date DESC NULLS LAST
            """,
            (f"%{product_name.strip()}%",)
        ).fetchall()

    pattern = re.compile(
        rf"(?<!\w){re.escape(product_name.strip())}(?!\w)",
        re.IGNORECASE
    )

    results = []

    for row in rows:
        for segment in split_customer_records(row[6]):
            if pattern.search(segment):
                results.append(make_result(row, segment))

    return results
