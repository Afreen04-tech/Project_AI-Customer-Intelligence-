from pathlib import Path
from io import BytesIO
from uuid import uuid4
from datetime import datetime, timezone
import json
import hashlib
import re
import sys
import os
import requests
from dotenv import load_dotenv

from fastapi import APIRouter, UploadFile, File, HTTPException
from pypdf import PdfReader
from docx import Document
try:
    from backend.preprocessing.eda import regenerate_charts_from_documents
except ModuleNotFoundError:
    from preprocessing.eda import regenerate_charts_from_documents

router = APIRouter(prefix="/documents", tags=["Document Analyzer"])

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

load_dotenv(dotenv_path=PROJECT_DIR / ".env")

from supabase import create_client

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SECRET_KEY") or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
SUPABASE_BUCKET = "nexaops-db"


def get_supabase_storage():
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("Supabase environment variables are missing")

    client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    return client.storage.from_(SUPABASE_BUCKET)

if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))
if os.getenv("VERCEL") == "1":
    DOCUMENT_DIR = Path("/tmp/nexaops_documents")
else:
    DOCUMENT_DIR = BACKEND_DIR / "data" / "documents"

UPLOAD_DIR = DOCUMENT_DIR / "uploads"
PROCESSED_DIR = DOCUMENT_DIR / "processed"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}

MONTHS = (
    "January|February|March|April|May|June|July|August|"
    "September|October|November|December"
)


def extract_text(file_bytes, extension):
    if extension == ".pdf":
        reader = PdfReader(BytesIO(file_bytes))
        return "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    if extension == ".docx":
        document = Document(BytesIO(file_bytes))
        paragraphs = [
            paragraph.text.strip()
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        table_text = []

        for table in document.tables:
            for row in table.rows:
                values = [
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text.strip()
                ]

                if values:
                    table_text.append(" | ".join(values))

        return "\n".join(paragraphs + table_text)

    if extension == ".txt":
        try:
            return file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            return file_bytes.decode("latin-1")

    raise ValueError("Unsupported file type")


def create_summary(text, max_sentences=4):
    cleaned = re.sub(r"\\s+", " ", text).strip()

    if not cleaned:
        return "No readable text was extracted from this document."

    customers = extract_customer_records(text)

    if customers:
        summaries = []

        for index, customer in enumerate(customers, 1):
            fields = [
                ("Customer Name", "customer_name"),
                ("Customer ID", "customer_id"),
                ("Email", "email"),
                ("Phone", "phone"),
                ("Product", "product"),
                ("Purchase Amount", "amount"),
                ("Issue", "issue"),
                ("Date", "date"),
            ]

            details = [
                f"{label}: {customer[key]}"
                for label, key in fields
                if customer.get(key)
            ]

            if details:
                summaries.append(
                    f"Customer {index}: " + " | ".join(details)
                )

        if summaries:
            return "\\n".join(summaries)

    sentences = re.split(r"(?<=[.!?])\\s+", cleaned)
    return " ".join(sentences[:max_sentences])[:1200]


def extract_entities(text):
    emails = sorted(set(re.findall(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        text
    )))

    phones = sorted(set(re.findall(
        r"(?<!\w)(?:\+?\d{1,3}[-.\s]?)?(?:\d[-.\s]?){9,12}\d(?!\w)",
        text
    )))

    date_pattern = (
        r"\b(?:"
        r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
        r"|\d{4}-\d{2}-\d{2}"
        rf"|\d{{1,2}}\s+(?:{MONTHS})\s+\d{{4}}"
        rf"|(?:{MONTHS})\s+\d{{1,2}},?\s+\d{{4}}"
        r")\b"
    )

    dates = sorted(set(re.findall(
        date_pattern,
        text,
        re.IGNORECASE
    )))

    return {
        "emails": emails[:50],
        "phone_numbers": phones[:50],
        "dates": dates[:50]
    }


def get_field(block, patterns):
    for pattern in patterns:
        match = re.search(
            rf"^\s*(?:{pattern})\s*[:=-]\s*(.+?)\s*$",
            block,
            re.IGNORECASE | re.MULTILINE
        )

        if match:
            value = match.group(1).strip()

            if value:
                return value

    return None


def extract_customer_records(text):
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    if not lines:
        return []

    name_pattern = r"^\s*(?:Customer\s+)?Name\s*:"
    id_pattern = r"^\s*Customer\s*(?:ID|Number|No\.?)\s*:"

    name_starts = [
        index for index, line in enumerate(lines)
        if re.match(name_pattern, line, re.IGNORECASE)
    ]

    id_starts = [
        index for index, line in enumerate(lines)
        if re.match(id_pattern, line, re.IGNORECASE)
    ]

    heading_starts = [
        index for index, line in enumerate(lines)
        if re.match(
            r"^Customer\s*#?\s*\d+\s*$",
            line,
            re.IGNORECASE
        )
    ]

    starts = sorted(set(
        name_starts or id_starts or heading_starts
    ))

    if starts:
        blocks = []

        for index, start in enumerate(starts):
            end = (
                starts[index + 1]
                if index + 1 < len(starts)
                else len(lines)
            )

            blocks.append("\n".join(lines[start:end]))
    else:
        full_text = "\n".join(lines)
        blocks = [
            paragraph.strip()
            for paragraph in re.split(r"\n\s*\n", full_text)
            if paragraph.strip()
        ]

    customers = []

    for block in blocks:
        customer = {
            "customer_name": get_field(block, [
                r"Customer\s+Name",
                r"Name"
            ]),
            "customer_id": get_field(block, [
                r"Customer\s+ID",
                r"Customer\s+Number",
                r"Customer\s+No\.?"
            ]),
            "email": get_field(block, [
                r"Email\s+Address",
                r"Email"
            ]),
            "phone": get_field(block, [
                r"Phone\s+Number",
                r"Mobile\s+Number",
                r"Contact\s+Number",
                r"Phone",
                r"Mobile"
            ]),
            "product": get_field(block, [
                r"Product\s+Name",
                r"Product",
                r"Item"
            ]),
            "amount": get_field(block, [
                r"Purchase\s+Amount",
                r"Order\s+Amount",
                r"Amount",
                r"Revenue",
                r"Price"
            ]),
            "issue": get_field(block, [
                r"Customer\s+Issue",
                r"Complaint",
                r"Issue",
                r"Problem"
            ]),
            "date": get_field(block, [
                r"Purchase\s+Date",
                r"Order\s+Date",
                r"Complaint\s+Date",
                r"Date"
            ])
        }

        if not customer["issue"]:
            issue_match = re.search(
                r"Customer\s+Complaint\s*\n\s*(.+)",
                block,
                re.IGNORECASE
            )

            if issue_match:
                customer["issue"] = issue_match.group(1).strip()

        if customer["customer_name"] or customer["customer_id"]:
            customers.append(customer)

    return customers[:500]


def llm_extract_customer_records(text):
    """Use Gemini for documents whose fields are not captured by rules."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or not text.strip():
        return []

    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    prompt = f"""Extract customer records from the document below.
Return only valid JSON in this exact shape: {{"customers": [{{
"customer_name": null, "customer_id": null, "email": null,
"phone": null, "product": null, "amount": null, "issue": null,
"date": null, "confidence": 0.0, "evidence": null
}}]}}.
Use null for missing fields. Do not invent values. Copy evidence exactly.
Document:
{text[:20000]}
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    try:
        response = requests.post(
            url,
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.0, "maxOutputTokens": 1200},
            },
            timeout=float(os.getenv("GEMINI_TIMEOUT", "20")),
        )
        response.raise_for_status()
        content = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip(), flags=re.IGNORECASE)
        payload = json.loads(content)
        records = payload.get("customers", [])
        return [record for record in records if isinstance(record, dict)][:500]
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError):
        return []


def save_metadata(metadata):
    metadata_path = PROCESSED_DIR / f"{metadata['document_id']}.json"

    with metadata_path.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=2, ensure_ascii=False)

    if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
        storage_path = f"metadata/{metadata['document_id']}.json"
        get_supabase_storage().upload(
            path=storage_path,
            file=json.dumps(metadata, ensure_ascii=False).encode("utf-8"),
            file_options={
                "content-type": "application/json",
                "upsert": "true"
            }
        )


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    original_name = Path(file.filename or "").name
    extension = Path(original_name).suffix.lower()

    if not original_name:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and TXT files are supported"
        )

    file_bytes = await file.read(MAX_FILE_SIZE + 1)

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 10 MB"
        )

    try:
        extracted_text = extract_text(file_bytes, extension)
    except Exception as error:
        raise HTTPException(
            status_code=422,
            detail=f"Could not read document: {str(error)}"
        )

    file_sha256 = hashlib.sha256(file_bytes).hexdigest()

    existing_metadata_items = []

    # Check local metadata
    for metadata_file in PROCESSED_DIR.glob("*.json"):
        try:
            with metadata_file.open("r", encoding="utf-8") as existing_file:
                existing_metadata_items.append(json.load(existing_file))
        except (OSError, json.JSONDecodeError):
            continue

    # Check persistent Supabase metadata
    if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
        try:
            storage = get_supabase_storage()
            stored_files = storage.list("metadata")

            for item in stored_files:
                filename = item.get("name", "")
                if filename.endswith(".json"):
                    data = storage.download(f"metadata/{filename}")
                    existing_metadata_items.append(
                        json.loads(data.decode("utf-8"))
                    )
        except Exception as error:
            raise HTTPException(
                status_code=503,
                detail=f"Unable to check existing documents: {error}"
            )

    for existing_metadata in existing_metadata_items:
        if existing_metadata.get("file_sha256") == file_sha256:
            return {
                "message": "This document has already been uploaded",
                "duplicate": True,
                "document": existing_metadata
            }

    customers = extract_customer_records(extracted_text)
    extraction_method = "rule_based"
    if not customers:
        customers = llm_extract_customer_records(extracted_text)
        extraction_method = "gemini_llm" if customers else "rule_based"

    document_id = str(uuid4())
    stored_name = f"{document_id}{extension}"

    (UPLOAD_DIR / stored_name).write_bytes(file_bytes)

    if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
        storage_path = f"documents/{stored_name}"
        try:
            get_supabase_storage().upload(
                path=storage_path,
                file=file_bytes,
                file_options={
                    "content-type": file.content_type or "application/octet-stream",
                    "upsert": "false"
                }
            )
        except Exception as error:
            raise HTTPException(
                status_code=503,
                detail=f"Supabase document storage failed: {error}"
            )
    elif os.getenv("VERCEL") == "1":
        raise HTTPException(
            status_code=503,
            detail="Supabase credentials are missing. Persistent document storage is unavailable."
        )


    (PROCESSED_DIR / f"{document_id}.txt").write_text(
        extracted_text,
        encoding="utf-8"
    )

    metadata = {
        "document_id": document_id,
        "file_sha256": file_sha256,
        "filename": original_name,
        "file_type": extension.lstrip(".").upper(),
        "file_size_bytes": len(file_bytes),
        "status": "completed" if extracted_text.strip() else "no_text_found",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "word_count": len(re.findall(r"\b\w+\b", extracted_text)),
        "character_count": len(extracted_text),
        "summary": create_summary(extracted_text),
        "entities": extract_entities(extracted_text),
        "total_customers": len(customers),
        "customers": customers,
        "extraction_method": extraction_method,
        "extracted_text": extracted_text[:50000],
        "note": (
            "Rule-based extraction with Gemini fallback when configured."
        )
    }

    save_metadata(metadata)

    rag_index = {"status": "not_indexed", "chunks_indexed": 0}

    if metadata["status"] == "completed":
        try:
            from backend.rag.service import index_document

            rag_index = index_document(
                UPLOAD_DIR / stored_name,
                document_id=document_id,
                source_filename=original_name,
                document_date=datetime.now(timezone.utc).date()
            )
            metadata["rag_index_status"] = "completed"
            metadata["rag_indexed_chunks"] = rag_index.get("chunks_indexed", 0)
        except Exception as error:
            rag_index = {
                "status": "failed",
                "error": str(error),
                "chunks_indexed": 0
            }
            metadata["rag_index_status"] = "failed"
            metadata["rag_indexed_chunks"] = 0
            metadata["rag_index_error"] = str(error)

        save_metadata(metadata)
    charts_updated = False
    chart_update_error = None

    if metadata["status"] == "completed":
        charts_updated = False

    return {
        "message": "Document uploaded and analyzed",
        "charts_updated": charts_updated,
        "chart_update_error": chart_update_error,
        "message": "Document uploaded and analyzed",
        "document": metadata
    }


@router.get("")
def list_documents():
    documents_by_id = {}

    # Read persistent metadata from Supabase
    if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
        try:
            storage = get_supabase_storage()
            files = storage.list("metadata")

            for item in files:
                filename = item.get("name", "")

                if not filename.endswith(".json"):
                    continue

                try:
                    file_data = storage.download(f"metadata/{filename}")
                    metadata = json.loads(file_data.decode("utf-8"))
                    document_id = metadata.get("document_id")

                    if document_id:
                        documents_by_id[document_id] = metadata

                except Exception:
                    continue

        except Exception as error:
            raise HTTPException(
                status_code=503,
                detail=f"Unable to read Supabase document metadata: {error}"
            )

    # Include local metadata for local development
    for metadata_file in PROCESSED_DIR.glob("*.json"):
        try:
            with metadata_file.open("r", encoding="utf-8") as file:
                metadata = json.load(file)

            document_id = metadata.get("document_id")

            if document_id:
                documents_by_id[document_id] = metadata

        except (OSError, json.JSONDecodeError):
            continue

    documents = [
        {
            key: metadata.get(key)
            for key in (
                "document_id",
                "filename",
                "file_type",
                "file_size_bytes",
                "status",
                "created_at",
                "word_count",
                "character_count",
                "total_customers",
                "rag_index_status",
                "rag_indexed_chunks",
                "rag_index_error"
            )
        }
        for metadata in documents_by_id.values()
    ]

    documents.sort(
        key=lambda item: item.get("created_at") or "",
        reverse=True
    )

    return {
        "total_documents": len(documents),
        "documents": documents
    }


@router.get("/knowledge-stats")
def knowledge_stats():
    try:
        from backend.rag.database import get_connection

        with get_connection() as connection:
            row = connection.execute("""
                SELECT COUNT(*) AS total_chunks,
                       COUNT(DISTINCT document_id) AS indexed_sources
                FROM rag_documents
            """).fetchone()

            sources = connection.execute("""
                SELECT document_id, source_file, COUNT(*) AS chunks
                FROM rag_documents
                GROUP BY document_id, source_file
                ORDER BY source_file
            """).fetchall()

        return {
            "total_chunks": row[0] or 0,
            "indexed_sources": row[1] or 0,
            "sources": [
                {"document_id": str(item[0]), "filename": item[1], "chunks": item[2]}
                for item in sources
            ]
        }
    except Exception as error:
        raise HTTPException(status_code=503, detail=f"Knowledge Base database error: {error}")

@router.get("/{document_id}")
def get_document(document_id: str):
    if not re.fullmatch(r"[a-f0-9-]{36}", document_id):
        raise HTTPException(status_code=400, detail="Invalid document ID")

    metadata_path = PROCESSED_DIR / f"{document_id}.json"
    metadata = None

    if metadata_path.exists():
        with metadata_path.open("r", encoding="utf-8") as file:
            metadata = json.load(file)
    elif SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
        try:
            storage = get_supabase_storage()
            file_data = storage.download(f"metadata/{document_id}.json")
            metadata = json.loads(file_data.decode("utf-8"))
        except Exception:
            metadata = None

    if not metadata:
        raise HTTPException(status_code=404, detail="Document not found")

    extracted_text = metadata.get("extracted_text", "")
    if extracted_text:
        metadata["summary"] = create_summary(extracted_text)
        save_metadata(metadata)

    return {"document": metadata}
