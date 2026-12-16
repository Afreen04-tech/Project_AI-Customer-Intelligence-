import os
import re

import requests

from fastapi import APIRouter
from pydantic import BaseModel, Field

from backend.rag.database import get_connection
from backend.rag.retrieval import (
    hybrid_search,
    customer_search,
    customer_id_search,
    find_customer_id,
    find_customer_name,
    find_customer_names_in_question,
    product_search
)

router = APIRouter(prefix="/rag", tags=["RAG Chat"])


def generate_llm_answer(question, context, sources):
    """Generate a grounded Gemini answer, or None when unavailable."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    source_text = "\n".join(
        f"- {item.get('source_file')}, page {item.get('page_number') or 1}"
        for item in sources
    ) or "- No source metadata available"
    prompt = f"""You answer questions about customer records.
Use only the supplied context. If the answer is not present, say exactly: I don't have information on that.
Do not invent values. Copy names, IDs, dates, and money amounts exactly from the context; never truncate or round a number. Answer the question in one or two sentences. Never paste or summarize the entire context, and never answer with a different customer's record. Include a final Sources line using only the supplied sources.

Question: {question}

Context:
{context[:12000]}

Sources:
{source_text}
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    try:
        response = requests.post(
            url,
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.1,
                    "maxOutputTokens": 256,
                },
            },
            # Keep general LLM requests within the chat latency budget.
            timeout=float(os.getenv("GEMINI_TIMEOUT", "8")),
        )
        response.raise_for_status()
        payload = response.json()
        return payload["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError):
        return None


class ChatRequest(BaseModel):
    question: str = Field(min_length=2)
    limit: int = Field(default=5, ge=1, le=10)


def find_source_filename(question):
    match = re.search(
        r'([A-Za-z0-9_-]+\.(?:txt|pdf|docx))',
        question,
        re.IGNORECASE
    )
    return match.group(1) if match else None


def find_explicit_customer_name(question):
    """Extract a natural-language possessive name without scanning the index."""
    match = re.search(
        r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})['’]s\b",
        question,
    )
    return match.group(1).strip() if match else None


def is_customer_specific_question(question):
    """Detect record lookups that must not fall back to broad semantic search."""
    return bool(re.search(
        r"\b(?:purchase\s+(?:amount|price|date)|product|email|phone|"
        r"complaint|issue|payment\s+status|delivery\s+status)\b",
        question,
        re.IGNORECASE,
    )) and bool(re.search(
        r"(?:'s\b|\bcustomer\s+id\b|\bcust\s*\d+\b|\bcustomer\b)",
        question,
        re.IGNORECASE,
    ))


def search_exact_source(filename):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT document_id, source_file, page_number, section,
                   document_date, chunk_index, content
            FROM rag_documents
            WHERE LOWER(source_file) = LOWER(%s)
            ORDER BY page_number, chunk_index
            """,
            (filename,)
        ).fetchall()

    results = []

    for row in rows:
        content = str(row[6] or "")
        parts = re.split(
            r"(?=Customer\s*Name\s*:)",
            content,
            flags=re.IGNORECASE
        )

        for part in parts:
            if part.strip():
                results.append({
                    "document_id": row[0],
                    "source_file": row[1],
                    "page_number": row[2] or 1,
                    "section": row[3],
                    "document_date": row[4],
                    "chunk_index": row[5],
                    "content": part.strip(),
                    "rrf_score": 1.0
                })

    return results


def extract_field(content, labels):
    label_pattern = "|".join(sorted(labels, key=len, reverse=True))

    next_labels = (
        r"Customer\s*Name|Customer\s*ID|Customer\s*Email|"
        r"Email|Phone|Product\s*Purchased|Product|"
        r"Purchase\s*Amount|Amount|Purchase\s*Date|Date|"
        r"Payment\s*Status|Delivery\s*Status|Issue|"
        r"Passport(?:\s*Number)?|Aadhaar(?:\s*Number)?|PAN"
    )

    headings = (
        r"Purchase\s*Details|Customer\s*Complaint|"
        r"Support\s*Team\s*Review|Customer\s*Support\s*Notes"
    )

    pattern = (
        rf"(?:^|\s)(?:{label_pattern})\s*:\s*"
        rf"(.*?)"
        rf"(?=\s+(?:(?:{next_labels})\s*:|(?:{headings})\b)|$)"
    )

    match = re.search(
        pattern, str(content),
        re.IGNORECASE | re.DOTALL
    )

    return re.sub(r"\s+", " ", match.group(1)).strip() if match else ""
def extract_customer_record(item):
    content = str(item.get("content", ""))

    name = extract_field(content, [r"Customer\s*Name"])
    customer_id = extract_field(content, [r"Customer\s*ID"])
    email = extract_field(content, [r"Customer\s*Email", r"Email"])
    product = extract_field(
        content,
        [r"Product\s*Purchased", r"Product"]
    )
    amount = extract_field(
        content,
        [r"Purchase\s*Amount", r"Amount"]
    )
    purchase_date = extract_field(
        content,
        [r"Purchase\s*Date", r"Date"]
    )

    date_match = re.search(
        r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}\s+[A-Za-z]+\s+\d{4})\b",
        purchase_date,
        re.IGNORECASE
    )
    purchase_date = date_match.group(0) if date_match else ''
    payment_status = extract_field(content, [r"Payment\s*Status"])
    delivery_status = extract_field(content, [r"Delivery\s*Status"])
    passport = extract_field(
        content,
        [r"Passport\s*Number", r"Passport"]
    )
    aadhaar = extract_field(
        content,
        [r"Aadhaar\s*Number", r"Aadhaar"]
    )
    pan = extract_field(content, [r"PAN\s*(?:Number)?"])

    complaint = extract_field(content, [r"Issue", r"Complaint"])

    if not complaint:
        match = re.search(
            r"\b(?:regarding|about)\s+(?:(?:a|an|the)\s+)?(.+?)(?=[.!?]|\s+The customer requested\b|$)",
            content,
            re.IGNORECASE | re.DOTALL
        )
        complaint = re.sub(r"\s+", " ", match.group(1)).strip() if match else ""

    customer_request = extract_field(
        content,
        [r"Customer Request", r"Requested Resolution", r"Resolution"]
    )

    if not customer_request:
        match = re.search(
            r"\b(?:the\s+)?customer\s+requested\s+(?:(?:a|an|the)\s+)?(.+?)(?=[.!?]|$)",
            content,
            re.IGNORECASE | re.DOTALL
        )
        customer_request = re.sub(
            r"\s+", " ", match.group(1)
        ).strip() if match else ""

    support_action = extract_field(
        content,
        [r"Support Action", r"Required Action"]
    )

    if not support_action:
        match = re.search(
            r"\bsupport team needs to\s+(.+?)(?=[.!?]|$)",
            content,
            re.IGNORECASE | re.DOTALL
        )
        support_action = re.sub(
            r"\s+", " ", match.group(1)
        ).strip() if match else ""

    amount_match = re.search(r"[\d,]+(?:\.\d+)?", amount)

    if amount_match:
        numeric_amount = float(
            amount_match.group().replace(",", "")
        )
        amount = f"{numeric_amount:,.0f}"

    return {
        "name": name,
        "customer_id": customer_id,
        "email": email,
        "product": product,
        "amount": amount,
        "purchase_date": purchase_date,
        "payment_status": payment_status,
        "delivery_status": delivery_status,
        "complaint": complaint,
        "customer_request": customer_request,
        "support_action": support_action,
        "passport": passport,
        "aadhaar": aadhaar,
        "pan": pan,
        "source": item.get("source_file", ""),
        "page": item.get("page_number", 1)
    }



def search_customer_request():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT document_id, source_file, page_number, section,
                   document_date, chunk_index, content
            FROM rag_documents
            WHERE content ILIKE '%refund%'
               OR content ILIKE '%money back%'
            ORDER BY document_date DESC NULLS LAST
            """
        ).fetchall()

    results = []
    for row in rows:
        parts = re.split(
            r"(?=Customer\s*Name\s*:)",
            str(row[6] or ""),
            flags=re.IGNORECASE
        )
        for part in parts:
            if re.search(r"\b(refun(?:d)?s?|money\s+back)\b", part, re.IGNORECASE):
                results.append({
                    "document_id": row[0],
                    "source_file": row[1],
                    "page_number": row[2] or 1,
                    "section": row[3],
                    "document_date": row[4],
                    "chunk_index": row[5],
                    "content": part.strip(),
                    "rrf_score": 1.0
                })
    return results


def find_customer_names(question):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT content
            FROM rag_documents
            WHERE content ILIKE '%Customer Name:%'
            """
        ).fetchall()

    question_lower = question.lower()
    matches = {}

    for row in rows:
        parts = re.split(
            r"(?=Customer\s*Name\s*:)",
            str(row[0] or ""),
            flags=re.IGNORECASE
        )

        for part in parts:
            name = extract_field(part, [r"Customer\s*Name"])

            if not name:
                continue

            words = name.split()

            if any(
                re.search(
                    rf"(?<!\w){re.escape(word)}(?!\w)",
                    question_lower
                )
                for word in words
                if len(word) > 1
            ):
                matches[name.lower()] = name

    return list(matches.values())


def find_product_mentions(question):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT content
            FROM rag_documents
            WHERE content ILIKE '%Product%'
            """
        ).fetchall()

    matches = {}

    for row in rows:
        parts = re.split(
            r"(?=Customer\s*Name\s*:)",
            str(row[0] or ""),
            flags=re.IGNORECASE
        )

        for part in parts:
            product = extract_field(
                part,
                [r"Product\s*Purchased", r"Product"]
            )

            if not product:
                continue

            if re.search(
                rf"(?<!\w){re.escape(product)}(?!\w)",
                question,
                re.IGNORECASE
            ):
                matches[product.lower()] = product

    return list(matches.values())


def build_customer_answer(record):
    if not record["name"] and not record["customer_id"]:
        return None

    fields = [
        ("Customer Name", record["name"]),
        ("Customer ID", record["customer_id"]),
        ("Email", record["email"]),
        ("Product", record["product"]),
        ("Purchase Amount", record["amount"]),
        ("Purchase Date", record["purchase_date"]),
        ("Payment Status", record["payment_status"]),
        ("Delivery Status", record["delivery_status"]),
        ("Complaint", record["complaint"]),
        ("Customer Request", record["customer_request"]),
        ("Support Action", record["support_action"])
    ]

    return "\n".join(
        f"{label}: {value}"
        for label, value in fields
        if value
    )


def build_concise_answer(question, records):
    """Answer structured customer questions without asking the LLM to format records."""
    q = question.lower()
    if not records:
        return "I don't have information on that."

    answers = []
    for record in records:
        name = record.get("name") or record.get("customer_id") or "The customer"
        if re.search(r"purchase\s+(?:amount|price)|\bhow much\b|\bamount\b", q):
            value = record.get("amount")
            if value:
                answers.append(f"{name}'s purchase amount is INR {value}.")
        elif re.search(r"\bproduct\b|what did .* purchase|what .* bought", q):
            value = record.get("product")
            if value:
                answers.append(f"{name} purchased {value}.")
        elif re.search(r"purchase\s+date|when did .* purchase", q):
            value = record.get("purchase_date")
            if value:
                answers.append(f"{name}'s purchase date is {value}.")
        elif re.search(r"\bcustomer\s+id\b", q):
            value = record.get("customer_id")
            if value:
                answers.append(f"{name}'s customer ID is {value}.")
        elif re.search(r"\bemail\b|e-mail", q):
            value = record.get("email")
            if value:
                answers.append(f"{name}'s email is {value}.")
        elif re.search(r"complaint|\bissue\b|problem", q):
            value = record.get("complaint")
            if value:
                answers.append(f"{name} reported: {value}.")

    return "\n".join(dict.fromkeys(answers)) or "I don't have information on that."


def build_sources(results):
    sources = []
    seen = set()

    for item in results:
        key = (item.get("source_file"), item.get("page_number"))

        if key in seen:
            continue

        seen.add(key)

        sources.append({
            "document": item.get("source_file"),
            "page": item.get("page_number"),
            "relevance_score": item.get("rrf_score", 1.0)
        })

    return sources


def requested_field_missing(question, records):
    q = question.lower()

    field_checks = [
        (
            r"passport",
            "passport"
        ),
        (
            r"aadhaar|aadhar",
            "aadhaar"
        ),
        (
            r"\bpan\b",
            "pan"
        ),
        (
            r"\bemail\b|e-mail",
            "email"
        ),
        (
            r"\bproduct\b|what did .* purchase|what .* bought",
            "product"
        ),
        (
            r"purchase amount|how much|amount",
            "amount"
        ),
        (
            r"purchase date|when did .* purchase",
            "purchase_date"
        ),
        (
            r"payment status",
            "payment_status"
        ),
        (
            r"delivery status",
            "delivery_status"
        ),
        (
            r"complaint|issue|problem",
            "complaint"
        ),
        (
            r"request|resolution|refund",
            "customer_request"
        )
    ]

    for pattern, field in field_checks:
        if re.search(pattern, q):
            if not any(record.get(field) for record in records):
                return True

    return False


def unique_records(results):
    records = []

    ignored_fields = {
        "name", "customer_id", "source_file",
        "page_number", "section", "document_date",
        "content", "document_id", "chunk_index", "rrf_score"
    }

    for item in results:
        record = extract_customer_record(item)

        if not record.get("name") and not record.get("customer_id"):
            continue

        identity = (
            record.get("name", "").strip().lower(),
            record.get("customer_id", "").strip().lower()
        )

        duplicate_index = None

        for index, existing in enumerate(records):
            existing_identity = (
                existing.get("name", "").strip().lower(),
                existing.get("customer_id", "").strip().lower()
            )

            if identity != existing_identity:
                continue

            important_fields = ("product", "amount")

            conflicts = any(
                str(record.get(field) or "").strip()
                and str(existing.get(field) or "").strip()
                and str(record.get(field)).strip().lower()
                    != str(existing.get(field)).strip().lower()
                for field in important_fields
            )

            if not conflicts:
                duplicate_index = index
                break

        if duplicate_index is None:
            records.append(record)
        else:
            existing = records[duplicate_index]

            for key, value in record.items():
                if key in ignored_fields:
                    continue

                if not str(existing.get(key) or "").strip() and str(value or "").strip():
                    existing[key] = value

    return records


@router.post("/chat")
def rag_chat(request: ChatRequest):
    question = request.question.strip()

    filename = find_source_filename(question)
    customer_id = find_customer_id(question)

    explicit_name = find_explicit_customer_name(question)
    customer_names = ([explicit_name] if explicit_name else
                      find_customer_names_in_question(question))
    products = find_product_mentions(question)
    refund_query = bool(
        re.search(r"\b(refun(?:d)?s?|money\s+back)\b", question, re.IGNORECASE)
        and re.search(r"\b(who|which|customer|customers)\b", question, re.IGNORECASE)
    )

    if filename:
        results = search_exact_source(filename)

    elif customer_id:
        results = customer_id_search(customer_id)

        if customer_names:
            expected_names = {
                name.strip().lower()
                for name in customer_names
            }

            results = [
                item for item in results
                if extract_customer_record(item)["name"].strip().lower()
                in expected_names
            ]

    elif refund_query and not customer_names:
        results = search_customer_request()

    elif customer_names:
        results = []

        for name in customer_names:
            results.extend(customer_search(name))

        # Keep only records whose parsed customer name was explicitly matched
        # in the question. This prevents another record from the same source
        # chunk (for example Imran Ali) leaking into an Arun Kumar answer.
        expected_names = {name.strip().lower() for name in customer_names}
        results = [
            item for item in results
            if extract_customer_record(item).get("name", "").strip().lower()
            in expected_names
        ]

    elif products:
        results = []

        for product in products:
            results.extend(product_search(product))

    elif is_customer_specific_question(question):
        # Never answer a customer lookup from unrelated semantic chunks.
        results = []

    else:
        results = hybrid_search(
            question,
            limit=request.limit
        )

    if not results:
        return {
            "answer": "I don't have information on that.",
            "sources": [],
            "retrieved_chunks": [],
            "answer_type": "fallback"
        }

    records = unique_records(results)

    if filename or customer_id or customer_names or products or refund_query:
        if not records:
            return {
                "answer": "I don't have information on that.",
                "sources": [],
                "retrieved_chunks": [],
                "answer_type": "fallback"
            }

        if requested_field_missing(question, records):
            return {
                "answer": "I don't have information on that.",
                "sources": [],
                "retrieved_chunks": [],
                "answer_type": "fallback"
            }

        if refund_query:
            answer_parts = []
            for record in records:
                if re.search(
                    r"\b(refun(?:d)?s?|money\s+back)\b",
                    record.get("customer_request", ""),
                    re.IGNORECASE
                ):
                    lines = [
                        f"{label}: {record[field]}"
                        for label, field in [
                            ("Customer Name", "name"),
                            ("Complaint", "complaint"),
                            ("Customer Request", "customer_request"),
                            ("Support Action", "support_action")
                        ]
                        if record.get(field)
                    ]
                    if lines:
                        answer_parts.append("\n".join(lines))
        else:
            answer_parts = [
                build_customer_answer(record)
                for record in records
            ]

        # Structured customer lookups are deterministic so the model cannot
        # mix records or echo an entire retrieved document. Refund queries
        # retain their multi-field response because they are already filtered
        # to matching support records above.
        answer = (
            "\n\n".join(part for part in answer_parts if part)
            if refund_query
            else build_concise_answer(question, records)
        )

        return {
            "answer": answer,
            "sources": build_sources(results),
            "retrieved_chunks": results,
            "answer_type": "structured_grounded"
        }

    answer = "\n\n".join(
        str(item.get("content", ""))
        for item in results[:3]
    )

    llm_answer = generate_llm_answer(
        question,
        answer,
        results
    )

    return {
        "answer": llm_answer or answer or "I don't have information on that.",
        "sources": build_sources(results),
        "retrieved_chunks": results,
        "answer_type": "grounded_llm" if llm_answer else "extractive"
    }

