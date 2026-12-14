from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from uuid import UUID
from psycopg.types.json import Jsonb

from backend.agent.engine import run_agent
from backend.rag.database import get_connection
from backend.agent.tools import execute_tool

router = APIRouter(prefix="/agent", tags=["AI Operations Agent"])

class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    conversation_id: str | None = None

class ApprovalRequest(BaseModel):
    decision: str
    review_note: str = ""

@router.post("/chat")
def agent_chat(request: AgentChatRequest):
    try:
        return run_agent(request.message, request.conversation_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Agent request failed.")

@router.get("/approvals")
def list_approvals():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, conversation_id, action_type, tool_name,
                       payload, status, created_at
                FROM pending_action
                WHERE status = 'pending'
                ORDER BY created_at DESC
            """)
            rows = cur.fetchall()

    return [
        {
            "id": str(row[0]),
            "conversation_id": str(row[1]),
            "action_type": row[2],
            "tool_name": row[3],
            "payload": row[4],
            "status": row[5],
            "created_at": row[6].isoformat() if row[6] else None
        }
        for row in rows
    ]

@router.post("/approvals/{action_id}/review")
def review_approval(action_id: str, request: ApprovalRequest):
    decision = request.decision.lower().strip()

    if decision not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Decision must be approve or reject.")

    try:
        action_uuid = UUID(action_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid action ID.")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT tool_name, payload, status
                FROM pending_action
                WHERE id = %s
                FOR UPDATE
            """, (action_uuid,))
            row = cur.fetchone()

            if not row:
                raise HTTPException(status_code=404, detail="Approval request not found.")

            tool_name, payload, current_status = row

            if current_status != "pending":
                raise HTTPException(status_code=409, detail="This action has already been reviewed.")

            if decision == "reject":
                cur.execute("""
                    UPDATE pending_action
                    SET status = 'rejected', reviewed_at = NOW(),
                        review_note = %s, reviewed_by = 'user'
                    WHERE id = %s
                """, (request.review_note, action_uuid))

                cur.execute("""
                    INSERT INTO agent_audit_logs
                    (conversation_id, action_id, event_type, tool_name, status,
                     input_summary, output_summary, metadata)
                    SELECT conversation_id, id, 'approval_rejection', tool_name, 'rejected',
                           %s, %s, '{}'::jsonb
                    FROM pending_action WHERE id = %s
                """, ("Action rejected", request.review_note or "No rejection note provided", action_uuid))

                return {"status": "rejected", "action_id": action_id}

            cur.execute("""
                UPDATE pending_action
                SET status = 'approved', reviewed_at = NOW(),
                    review_note = %s, reviewed_by = 'user'
                WHERE id = %s
            """, (request.review_note, action_uuid))

            result = execute_tool(tool_name, payload, approved=True)

            cur.execute("""
                UPDATE pending_action
                SET status = 'executed', execution_result = %s,
                    executed_at = NOW()
                WHERE id = %s
            """, (Jsonb(result), action_uuid))

            cur.execute("""
                INSERT INTO agent_audit_logs
                (conversation_id, action_id, event_type, tool_name, status,
                 input_summary, output_summary, metadata)
                SELECT conversation_id, id, 'approval_execution', %s, 'executed',
                       %s, %s, '{}'::jsonb
                FROM pending_action WHERE id = %s
            """, (tool_name, "Approved action", "Execution completed", action_uuid))

    return {
        "status": "executed",
        "action_id": action_id,
        "tool": tool_name,
        "result": result
    }

@router.get("/audit")
def get_agent_audit(limit: int = 50):
    limit = max(1, min(limit, 200))

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, event_type, tool_name, status,
                       input_summary, output_summary, created_at
                FROM agent_audit_logs
                ORDER BY created_at DESC
                LIMIT %s
            """, (limit,))
            rows = cur.fetchall()

    return [
        {
            "id": row[0],
            "event_type": row[1],
            "tool_name": row[2],
            "status": row[3],
            "input": row[4],
            "output": row[5],
            "created_at": row[6].isoformat() if row[6] else None
        }
        for row in rows
    ]

