import json
import re
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import requests
from jsonschema import validate

from backend.agent.ml_tools import predict_churn, predict_revenue
from backend.rag.retrieval import (
    hybrid_search,
    find_customer_names_in_question,
    split_customer_records
)


ROOT = Path(__file__).resolve().parents[2]
CUSTOMER_DATA = ROOT / "backend" / "data" / "processed" / "customer_360.csv"
REPORT_DATA = ROOT / "backend" / "ml" / "reports" / "ml_summary.json"


def query_sales_db(search_term, limit=10):
    if not CUSTOMER_DATA.exists():
        raise FileNotFoundError("Customer sales dataset not found.")

    df = pd.read_csv(CUSTOMER_DATA)
    term = str(search_term).strip().lower()

    if not term:
        raise ValueError("Search term cannot be empty.")

    mask = df.astype(str).apply(
        lambda column: column.str.lower().str.contains(
            term, regex=False, na=False
        )
    ).any(axis=1)

    results = df[mask].head(min(max(int(limit), 1), 20))
    return {
        "count": len(results),
        "records": json.loads(results.drop(columns=["age", "gender", "monthly_income"], errors="ignore").to_json(orient="records", date_format="iso"))
    }


def search_knowledge_base(query, limit=5):
    safe_limit = min(max(int(limit), 1), 10)

    customer_names = find_customer_names_in_question(query)

    results = hybrid_search(
        query,
        limit=20 if customer_names else safe_limit,
        candidate_limit=100
    )

    if customer_names:
        expected_names = {
            " ".join(name.lower().split())
            for name in customer_names
        }

        filtered = []

        for item in results:
            content = str(item.get("content", ""))

            for segment in split_customer_records(content):
                match = re.search(
                    r"Customer\s*Name\s*:\s*(.+?)(?=\s+(?:Customer\s*ID|Customer\s*Email|Email|Phone|Date|Product|Purchase\s*Amount|Amount|Issue)\s*:|$)",
                    segment,
                    re.IGNORECASE
                )

                if not match:
                    continue

                name = " ".join(match.group(1).lower().split())

                if name not in expected_names:
                    continue

                product_match = re.search(
                    r"Product(?:\s+Purchased)?\s*:\s*(.+?)(?=\s+(?:Purchase\s*Amount|Amount|Purchase\s*Date|Date|Payment\s*Status|Delivery\s*Status|Issue|Customer\s*ID|Email|Phone)\s*:|$)",
                    segment,
                    re.IGNORECASE
                )

                requested_product = (
                    product_match.group(1).strip()
                    if product_match else ""
                )

                if requested_product and re.search(
                    r"\b(?:product|purchased|purchase|bought|buy|laptop|mobile|tablet|smartphone|headphones|earbuds|smartwatch|watch|iphone)\b",
                    query,
                    re.IGNORECASE
                ):
                    if not re.search(
                        rf"(?<!\w){re.escape(requested_product)}(?!\w)",
                        query,
                        re.IGNORECASE
                    ):
                        continue

                filtered.append({
                    **item,
                    "content": segment.strip()
                })

        results = filtered

        from datetime import datetime

        deduplicated = []
        seen_records = set()

        for item in results:
            content = str(item.get("content", ""))

            customer_id = re.search(r"\bCUST\d+\b", content, re.I)

            product_match = re.search(
                r"\bProduct(?:\s+Purchased)?\s*:\s*(.+?)(?=\s+(?:Purchase\s*Amount|Amount|Purchase\s*Date|Date|Payment\s*Status|Delivery\s*Status|Issue|Customer\s*ID|Email|Phone)\s*:|$)",
                content, re.I
            )

            if product_match:
                product = product_match.group(1).strip()
            else:
                product_match = re.search(
                    r"\bpurchased\s+(?:a|an|the)\s+([a-z][a-z0-9 -]*?)(?=\s+(?:for|on|with|and)|[.,;]|$)",
                    content, re.I
                )
                product = product_match.group(1).strip() if product_match else ""

            amount_match = re.search(
                r"\b(?:Purchase\s*Amount|Amount)\s*:\s*(?:INR|Rs\.?)?\s*[^\w\d]{0,3}([\d,]+(?:\.\d+)?)",
                content, re.I
            )

            if not amount_match:
                amount_match = re.search(
                    r"\bfor\s+(?:INR|Rs\.?)?\s*[^\w\d]{0,3}([\d,]+(?:\.\d+)?)",
                    content, re.I
                )

            date_match = re.search(
                r"\b(?:Purchase\s*Date|Date)\s*:\s*(\d{4}-\d{2}-\d{2}|\d{1,2}\s+[A-Za-z]+\s+\d{4})",
                content, re.I
            )

            if all((customer_id, product, amount_match, date_match)):
                date_value = date_match.group(1).strip()

                for fmt in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y"):
                    try:
                        date_value = datetime.strptime(date_value, fmt).date().isoformat()
                        break
                    except ValueError:
                        pass

                key = (
                    customer_id.group().upper(),
                    product.lower(),
                    amount_match.group(1).replace(",", ""),
                    date_value
                )

                if key in seen_records:
                    continue

                seen_records.add(key)

            deduplicated.append(item)

        results = deduplicated

    return [
        {
            "content": item.get("content", ""),
            "source_file": item.get("source_file"),
            "page_number": item.get("page_number"),
            "section": item.get("section"),
            "document_date": str(item.get("document_date")),
            "relevance_score": item.get("rrf_score")
        }
        for item in results[:safe_limit]
    ]


def predict_customer_churn(data, model_name="random_forest"):
    return predict_churn(data, model_name)


def predict_customer_revenue(data, model_name="lasso_regression"):
    return predict_revenue(data, model_name)


def fetch_external_api(url):
    parsed = urlparse(url)

    allowed_hosts = {
        "api.open-meteo.com",
        "jsonplaceholder.typicode.com"
    }

    if parsed.scheme != "https" or parsed.hostname not in allowed_hosts:
        raise ValueError("External API host is not allowlisted.")

    response = requests.get(url, timeout=10)
    response.raise_for_status()

    try:
        return response.json()
    except ValueError:
        return {"text": response.text[:2000]}


def draft_email(to, subject, body):
    return {
        "status": "draft_created",
        "to": to,
        "subject": subject,
        "body": body,
        "note": "Mock email only. Nothing was sent."
    }


def send_email_mock(to, subject, body):
    return {
        "status": "mock_send_completed",
        "to": to,
        "subject": subject,
        "note": "Simulation only. No real email was sent."
    }


def update_crm_record(customer_id, field, value):
    return {
        "status": "mock_update_completed",
        "customer_id": customer_id,
        "field": field,
        "new_value": value,
        "note": "Simulation only. No external CRM was modified."
    }


def generate_summary_report(topic):
    if not REPORT_DATA.exists():
        raise FileNotFoundError("ML summary report not found.")

    with REPORT_DATA.open("r", encoding="utf-8") as file:
        report = json.load(file)

    return {
        "topic": topic,
        "report": report
    }


TOOL_REGISTRY = {
    "query_sales_db": {
        "function": query_sales_db,
        "requires_approval": False,
        "schema": {
            "type": "object",
            "properties": {
                "search_term": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 20}
            },
            "required": ["search_term"],
            "additionalProperties": False
        }
    },
    "search_knowledge_base": {
        "function": search_knowledge_base,
        "requires_approval": False,
        "schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 10}
            },
            "required": ["query"],
            "additionalProperties": False
        }
    },
    "predict_customer_churn": {
        "function": predict_customer_churn,
        "requires_approval": False,
        "schema": {
            "type": "object",
            "properties": {
                "data": {"type": "object"},
                "model_name": {"type": "string"}
            },
            "required": ["data"],
            "additionalProperties": False
        }
    },
    "predict_customer_revenue": {
        "function": predict_customer_revenue,
        "requires_approval": False,
        "schema": {
            "type": "object",
            "properties": {
                "data": {"type": "object"},
                "model_name": {"type": "string"}
            },
            "required": ["data"],
            "additionalProperties": False
        }
    },
    "fetch_external_api": {
        "function": fetch_external_api,
        "requires_approval": False,
        "schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "format": "uri"}
            },
            "required": ["url"],
            "additionalProperties": False
        }
    },
    "draft_email": {
        "function": draft_email,
        "requires_approval": False,
        "schema": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string"},
                "body": {"type": "string"}
            },
            "required": ["to", "subject", "body"],
            "additionalProperties": False
        }
    },
    "send_email_mock": {
        "function": send_email_mock,
        "requires_approval": True,
        "schema": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string"},
                "body": {"type": "string"}
            },
            "required": ["to", "subject", "body"],
            "additionalProperties": False
        }
    },
    "update_crm_record": {
        "function": update_crm_record,
        "requires_approval": True,
        "schema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string"},
                "field": {"type": "string"},
                "value": {"type": "string"}
            },
            "required": ["customer_id", "field", "value"],
            "additionalProperties": False
        }
    },
    "generate_summary_report": {
        "function": generate_summary_report,
        "requires_approval": False,
        "schema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string"}
            },
            "required": ["topic"],
            "additionalProperties": False
        }
    }
}


def execute_tool(tool_name, arguments, approved=False):
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool: {tool_name}")

    tool = TOOL_REGISTRY[tool_name]
    validate(instance=arguments, schema=tool["schema"])

    if tool["requires_approval"] and not approved:
        return {
            "status": "approval_required",
            "tool_name": tool_name,
            "arguments": arguments
        }

    return tool["function"](**arguments)
