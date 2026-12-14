from pathlib import Path
from datetime import date
from docx import Document
from pypdf import PdfReader


def extract_document(file_path):
    path = Path(file_path)
    suffix = path.suffix.lower()
    pages = []

    if suffix == ".pdf":
        reader = PdfReader(str(path))
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append({
                    "page_number": page_number,
                    "text": text
                })

    elif suffix == ".docx":
        document = Document(str(path))
        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        )
        if text.strip():
            pages.append({
                "page_number": None,
                "text": text
            })

    elif suffix == ".txt":
        text = path.read_text(encoding="utf-8", errors="ignore")
        if text.strip():
            pages.append({
                "page_number": None,
                "text": text
            })

    else:
        raise ValueError("Supported formats: PDF, DOCX, TXT")

    return pages


def split_into_chunks(text, chunk_size=800, overlap=150):
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap")

    text = " ".join(text.split())
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks


def prepare_document(file_path):
    path = Path(file_path)
    pages = extract_document(path)
    records = []

    for page in pages:
        chunks = split_into_chunks(page["text"])

        for index, chunk in enumerate(chunks):
            records.append({
                "source_file": path.name,
                "page_number": page["page_number"],
                "section": None,
                "document_date": date.today(),
                "chunk_index": index,
                "content": chunk
            })

    return records
