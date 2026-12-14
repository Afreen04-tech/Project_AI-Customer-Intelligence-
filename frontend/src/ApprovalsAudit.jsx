import { useEffect, useState } from "react";
import { CheckCircle, XCircle, RefreshCw, ClipboardCheck, ShieldCheck } from "lucide-react";
import "./ApprovalsAudit.css";

const API = "https://project-ai-customer-intelligence-tp.vercel.app";

export default function ApprovalsAudit() {
  const [approvals, setApprovals] = useState([]);
  const [audit, setAudit] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const [approvalResponse, auditResponse] = await Promise.all([
        fetch(`${API}/agent/approvals`),
        fetch(`${API}/agent/audit?limit=50`)
      ]);

      if (!approvalResponse.ok || !auditResponse.ok) {
        throw new Error("Could not load approval records.");
      }

      setApprovals(await approvalResponse.json());
      setAudit(await auditResponse.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function reviewAction(id, decision) {
    try {
      const response = await fetch(`${API}/agent/approvals/${id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          decision,
          review_note: `Reviewed through NexaOps dashboard: ${decision}`
        })
      });

      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Review failed.");

      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  return (
    <div className="approval-page">
      <div className="approval-header">
        <div>
          <span className="approval-eyebrow">NEXAOPS GOVERNANCE</span>
          <h2>Approvals & Audit</h2>
          <p>Review sensitive agent actions and monitor execution history.</p>
        </div>
        <button className="approval-refresh" onClick={loadData}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      <div className="approval-stats">
        <div className="approval-stat">
          <ClipboardCheck size={21} />
          <span>Pending approvals</span>
          <strong>{approvals.filter(item => item.status === "pending").length}</strong>
        </div>
        <div className="approval-stat">
          <ShieldCheck size={21} />
          <span>Audit records</span>
          <strong>{audit.length}</strong>
        </div>
      </div>

      {error && <div className="approval-error">{error}</div>}

      <section className="approval-section">
        <h3>Pending Action Requests</h3>

        {loading ? (
          <p>Loading approval records...</p>
        ) : approvals.length === 0 ? (
          <p className="approval-empty">No approval requests available.</p>
        ) : (
          <div className="approval-list">
            {approvals.map(item => (
              <div className="approval-card" key={item.id}>
                <div className="approval-card-top">
                  <strong>{item.tool_name}</strong>
                  <span className={`approval-badge ${item.status}`}>
                    {item.status}
                  </span>
                </div>
                <pre>{JSON.stringify(item.payload, null, 2)}</pre>
                <small>{item.created_at ? new Date(item.created_at).toLocaleString() : ""}</small>

                {item.status === "pending" && (
                  <div className="approval-actions">
                    <button onClick={() => reviewAction(item.id, "approve")}>
                      <CheckCircle size={16} /> Approve
                    </button>
                    <button onClick={() => reviewAction(item.id, "reject")}>
                      <XCircle size={16} /> Reject
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="approval-section">
        <h3>Audit History</h3>
        {audit.length === 0 ? (
          <p className="approval-empty">No audit records available.</p>
        ) : (
          <div className="approval-audit-list">
            {audit.map(item => (
              <div className="approval-audit-row" key={item.id}>
                <div>
                  <strong>{item.event_type}</strong>
                  <small>{item.tool_name || "Agent"} · {item.created_at ? new Date(item.created_at).toLocaleString() : ""}</small>
                </div>
                <span>{item.status}</span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

