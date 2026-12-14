
import json
from pathlib import Path
from datetime import date, datetime

from backend.rag.ingestion import prepare_document
from backend.rag.storage import store_chunks, get_document_count

BACKEND_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BACKEND_DIR / "data" / "documents" / "uploads"
PROCESSED_DIR = BACKEND_DIR / "data" / "documents" / "processed"


def index_document(file_path, document_id, source_filename=None, document_date=None):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Document not found: {path}")

    records = prepare_document(path)

    for record in records:
        record["document_id"] = document_id
        record["source_file"] = source_filename or path.name
        record["page_number"] = record["page_number"] or 0

        if document_date:
            record["document_date"] = document_date

    indexed = store_chunks(records)

    return {
        "document_id": document_id,
        "filename": source_filename or path.name,
        "chunks_indexed": indexed,
        "total_chunks": get_document_count(),
        "status": "completed" if indexed else "no_text_found"
    }


def index_existing_documents():
    results = []

    for upload in UPLOAD_DIR.iterdir():
        if not upload.is_file() or upload.suffix.lower() not in {".pdf", ".docx", ".txt"}:
            continue

        metadata_path = PROCESSED_DIR / f"{upload.stem}.json"

        if not metadata_path.exists():
            continue

        with metadata_path.open("r", encoding="utf-8") as file:
            metadata = json.load(file)

        if metadata.get("status") != "completed":
            continue

        created_at = metadata.get("created_at")
        document_date = (
            datetime.fromisoformat(created_at.replace("Z", "+00:00")).date()
            if created_at else date.today()
        )

        results.append(
            index_document(
                upload,
                document_id=metadata["document_id"],
                source_filename=metadata.get("filename", upload.name),
                document_date=document_date
            )
        )

    return {
        "documents_processed": len(results),
        "total_chunks": get_document_count(),
        "results": results
    }
