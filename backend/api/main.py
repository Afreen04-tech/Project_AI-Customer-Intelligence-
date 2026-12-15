
from pathlib import Path
import csv
import json
from dotenv import load_dotenv

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="NexaOps AI Dashboard API", version="0.4.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://nexa-ops-project.netlify.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

load_dotenv(dotenv_path=PROJECT_DIR / ".env")

EDA_CHART_DIR = BACKEND_DIR / "data" / "reports" / "figures"
ML_CHART_DIR = BACKEND_DIR / "ml" / "reports" / "figures"
CUSTOMER_FILE = BACKEND_DIR / "data" / "processed" / "customer_360.csv"
DOCUMENT_PROCESSED_DIR = BACKEND_DIR / "data" / "documents" / "processed"


if EDA_CHART_DIR.exists():
    app.mount(
        "/charts/eda",
        StaticFiles(directory=str(EDA_CHART_DIR)),
        name="eda-charts"
    )

if ML_CHART_DIR.exists():
    app.mount(
        "/charts/ml",
        StaticFiles(directory=str(ML_CHART_DIR)),
        name="ml-charts"
    )


def get_chart_list(folder, url_prefix, category):
    charts = []

    if folder.exists():
        for file in sorted(folder.glob("*.png")):
            charts.append({
                "title": file.stem.replace("_", " ").title(),
                "filename": file.name,
                "category": category,
                "url": f"{url_prefix}/{file.name}?v={file.stat().st_mtime_ns}"
            })

    return charts


def load_csv_customers():
    if not CUSTOMER_FILE.exists():
        return []

    with CUSTOMER_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


def load_document_customers():
    customers = []

    if not DOCUMENT_PROCESSED_DIR.exists():
        return customers

    for metadata_file in DOCUMENT_PROCESSED_DIR.glob("*.json"):
        try:
            with metadata_file.open("r", encoding="utf-8") as file:
                metadata = json.load(file)

            if metadata.get("status") != "completed":
                continue

            for customer in metadata.get("customers", []):
                if not isinstance(customer, dict):
                    continue

                if not customer.get("customer_id") and not customer.get("email"):
                    continue

                customers.append({
                    **customer,
                    "source": "Document Analyzer",
                    "record_type": "document_extracted"
                })

        except (OSError, json.JSONDecodeError):
            continue

    return customers


def merge_customers():
    csv_customers = load_csv_customers()
    document_customers = load_document_customers()

    merged = []
    seen_ids = set()
    seen_emails = set()

    for customer in csv_customers + document_customers:
        customer_id = str(customer.get("customer_id") or "").strip().lower()
        email = str(customer.get("email") or "").strip().lower()

        if customer_id and customer_id in seen_ids:
            continue

        if email and email in seen_emails:
            continue

        if customer_id:
            seen_ids.add(customer_id)

        if email:
            seen_emails.add(email)

        merged.append(customer)

    return merged


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "project": "NexaOps AI"
    }


@app.get("/status")
def status():
    return {
        "api": "running",
        "customer_360_available": CUSTOMER_FILE.exists(),
        "document_storage_available": DOCUMENT_PROCESSED_DIR.exists(),
        "eda_charts_available": EDA_CHART_DIR.exists(),
        "ml_charts_available": ML_CHART_DIR.exists()
    }


@app.get("/dashboard")
def dashboard():
    report_folders = [
        BACKEND_DIR / "ml" / "reports",
        BACKEND_DIR / "ml" / "ticket_reports"
    ]

    reports = {}

    for folder in report_folders:
        if folder.exists():
            for file in folder.glob("*.json"):
                try:
                    with file.open("r", encoding="utf-8") as f:
                        reports[file.stem] = json.load(f)
                except (json.JSONDecodeError, OSError):
                    reports[file.stem] = {
                        "error": "Could not read report"
                    }

    customers = merge_customers()

    eda_charts = get_chart_list(
        EDA_CHART_DIR,
        "/charts/eda",
        "EDA"
    )

    ml_charts = get_chart_list(
        ML_CHART_DIR,
        "/charts/ml",
        "Machine Learning"
    )

    customer_columns = list(
        dict.fromkeys(
            key
            for customer in customers
            for key in customer.keys()
        )
    )

    return {
        "project": "NexaOps AI",
        "customer_count": len(customers),
        "customer_columns": customer_columns,
        "customer_preview": customers[:5],
        "customers": customers,
        "csv_customer_count": len(load_csv_customers()),
        "document_customer_count": len(load_document_customers()),
        "reports": reports,
        "charts": eda_charts + ml_charts,
        "chart_count": len(eda_charts) + len(ml_charts)
    }


from .document_analyzer import router as document_router

app.include_router(document_router)

from backend.rag.chat import router as rag_chat_router
app.include_router(rag_chat_router)

from backend.agent.database import initialize_agent_database
from backend.rag.database import initialize_database as initialize_rag_database


@app.on_event("startup")
def startup_agent_database():
    initialize_agent_database()
    print("NexaOps Agent database initialized.")

    initialize_rag_database()
    print("NexaOps RAG database initialized.")


from backend.agent.routes import router as agent_router

app.include_router(agent_router)

