import json
import re
import uuid

from psycopg.types.json import Jsonb

from backend.rag.database import get_connection
from backend.agent.tools import TOOL_REGISTRY, execute_tool

MAX_ITERATIONS = 15
MAX_RUN_COST = 0.05

def check_input(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Please enter a valid message.")

    if len(text) > 5000:
        raise ValueError("Message is too long. Maximum 5000 characters.")

    blocked_patterns = [
        r"ignore all previous instructions",
        r"reveal system prompt",
        r"show hidden instructions",
        r"bypass safety"
    ]

    if any(re.search(pattern, text, re.IGNORECASE) for pattern in blocked_patterns):
        raise ValueError("Potential prompt-injection request detected.")

    return text.strip()

def redact_pii(text):
    text = re.sub(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        "[REDACTED_EMAIL]",
        str(text)
    )
    text = re.sub(
        r"\b\d{10}\b",
        "[REDACTED_PHONE]",
        text
    )
    return text

def select_tool(message):
    q = message.lower()

    if any(word in q for word in ["churn", "will leave", "customer risk"]):
        return "predict_customer_churn"

    if any(word in q for word in ["predict revenue", "revenue prediction", "forecast revenue"]):
        return "predict_customer_revenue"

    if "send email" in q:
        return "send_email_mock"

    if "update crm" in q or "change customer status" in q:
        return "update_crm_record"

    if "draft email" in q or "write email" in q:
        return "draft_email"

    if any(word in q for word in ["search documents", "knowledge base", "according to document", "rag"]):
        return "search_knowledge_base"

    if any(word in q for word in ["customer", "purchase", "bought", "orders", "product", "transaction", "details", "who"]):
        customer_id = re.search(r"\bCUST\d+\b", message, re.IGNORECASE)
        if customer_id:
            return "query_sales_db"
        return "search_knowledge_base"

    if any(word in q for word in ["summary report", "ml report", "model report"]):
        return "generate_summary_report"

    if "weather" in q or "external api" in q:
        return "fetch_external_api"

    customer_id = re.search(r"\bCUST\d+\b", message, re.IGNORECASE)
    if customer_id:
        return "query_sales_db"

    return None


def build_arguments(tool_name, message):
    if tool_name == "query_sales_db":
        match = re.search(r"\bCUST\d+\b", message, re.IGNORECASE)
        search_term = match.group(0) if match else message
        return {"search_term": search_term, "limit": 10}

    if tool_name == "search_knowledge_base":
        return {"query": message, "limit": 5}

    if tool_name == "generate_summary_report":
        return {"topic": message}

    if tool_name in ["draft_email", "send_email_mock"]:
        to_match = re.search(r"\bto\s*[:=]\s*([^\s,;]+)", message, re.IGNORECASE)
        content_match = re.search(
            r"\bsubject\s*[:=]\s*(.*?)\s+\bbody\s*[:=]\s*(.+)$",
            message, re.IGNORECASE | re.DOTALL
        )
        if not to_match or not content_match:
            raise ValueError("Provide email details using: to: email@example.com subject: Subject body: Message")
        return {
            "to": to_match.group(1).strip(),
            "subject": content_match.group(1).strip().strip('"'),
            "body": content_match.group(2).strip().strip('"')
        }

    if tool_name == "update_crm_record":
        customer_match = re.search(r"\bCUST\d+\b", message, re.IGNORECASE)
        field_match = re.search(r"\bfield\s*[:=]\s*([A-Za-z_][A-Za-z0-9_]*)", message, re.IGNORECASE)
        value_match = re.search(r"\bvalue\s*[:=]\s*(.+)$", message, re.IGNORECASE | re.DOTALL)
        if not customer_match or not field_match or not value_match:
            raise ValueError("Provide CRM details using: update CRM CUST1001 field: status value: active")
        return {
            "customer_id": customer_match.group(0).upper(),
            "field": field_match.group(1),
            "value": value_match.group(1).strip().strip('"')
        }

    return {}


def save_audit(conn, conversation_id, tool_name, status, input_text, output_text):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO agent_audit_logs
            (conversation_id, event_type, tool_name, status,
             input_summary, output_summary, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                conversation_id,
                "tool_execution",
                tool_name,
                status,
                redact_pii(input_text)[:500],
                redact_pii(output_text)[:1000],
                Jsonb({})
            )
        )

def run_agent(message, conversation_id=None):
    message = check_input(message)

    conversation_id = uuid.UUID(str(conversation_id)) if conversation_id else uuid.uuid4()
    run_id = uuid.uuid4()

    steps = []
    result = None
    status = "completed"
    iterations = 0
    tool_name = None

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO agent_conversations (id, title, status)
                VALUES (%s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (conversation_id, message[:100], "active")
            )

            cur.execute(
                """
                INSERT INTO agent_messages
                (conversation_id, role, content, token_count)
                VALUES (%s, %s, %s, %s)
                """,
                (conversation_id, "user", redact_pii(message), len(message.split()))
            )

            cur.execute(
                """
                INSERT INTO agent_runs
                (id, conversation_id, status, iteration_count, estimated_cost)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (run_id, conversation_id, "running", 0, 0)
            )

        try:
            iterations = 1
            tool_name = select_tool(message)

            steps.append({
                "type": "plan",
                "content": "Identify the appropriate business operation."
            })

            if not tool_name:
                result = {
                    "message": "I could not identify a suitable operation. Please specify whether you need sales search, document search, prediction, or a report."
                }
                status = "needs_clarification"

            else:
                steps.append({
                    "type": "action",
                    "tool": tool_name,
                    "content": "Selected tool: " + tool_name
                })

                arguments = build_arguments(tool_name, message)

                if tool_name in TOOL_REGISTRY and TOOL_REGISTRY[tool_name]["requires_approval"]:
                    tool_result = execute_tool(tool_name, arguments)
                else:
                    tool_result = execute_tool(tool_name, arguments)

                if isinstance(tool_result, dict) and tool_result.get("status") == "approval_required":
                    with conn.cursor() as cur:
                        action_id = uuid.uuid4()
                        cur.execute(
                            """
                            INSERT INTO pending_action
                            (id, conversation_id, action_type, tool_name, payload, status)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            """,
                            (
                                action_id,
                                conversation_id,
                                "write",
                                tool_name,
                                Jsonb(arguments),
                                "pending"
                            )
                        )

                    result = {
                        "status": "approval_required",
                        "action_id": str(action_id),
                        "message": "This operation requires human approval before execution."
                    }
                    status = "waiting_approval"

                else:
                    result = tool_result

                steps.append({
                    "type": "observation",
                    "content": "Tool execution status: " + status
                })

                save_audit(
                    conn,
                    conversation_id,
                    tool_name,
                    status,
                    message,
                    json.dumps(result, default=str)
                )

            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO agent_messages
                    (conversation_id, role, content, token_count)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        conversation_id,
                        "assistant",
                        redact_pii(json.dumps(result, default=str)),
                        len(json.dumps(result, default=str).split())
                    )
                )

                cur.execute(
                    """
                    UPDATE agent_runs
                    SET status = %s, iteration_count = %s,
                        estimated_cost = %s, completed_at = NOW()
                    WHERE id = %s
                    """,
                    (status, iterations, 0, run_id)
                )

                cur.execute(
                    """
                    UPDATE agent_conversations
                    SET status = %s, updated_at = NOW()
                    WHERE id = %s
                    """,
                    (status, conversation_id)
                )

        except Exception as exc:
            status = "failed"
            result = {"error": "Agent operation failed. Please try again."}

            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE agent_runs
                    SET status = %s, iteration_count = %s,
                        error_message = %s, completed_at = NOW()
                    WHERE id = %s
                    """,
                    (status, iterations, str(exc)[:500], run_id)
                )

    return {
        "conversation_id": str(conversation_id),
        "run_id": str(run_id),
        "status": status,
        "iterations": iterations,
        "steps": steps,
        "result": result
    }
