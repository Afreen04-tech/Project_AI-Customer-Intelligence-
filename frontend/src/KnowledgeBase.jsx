import React, { useEffect, useMemo, useState } from "react";
import "./KnowledgeBase.css";

const API = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

export default function KnowledgeBase() {
  const [documents, setDocuments] = useState([]);
  const [dbStats, setDbStats] = useState({ total_chunks: 0, indexed_sources: 0, sources: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState(null);

  const loadDocuments = async () => {
    try {
      setLoading(true);
      setError("");
      const [response, statsResponse] = await Promise.all([
        fetch(`${API}/documents`),
        fetch(`${API}/documents/knowledge-stats`)
      ]);
      if (!response.ok) throw new Error(`Documents API returned ${response.status}`);
      if (!statsResponse.ok) throw new Error(`Knowledge stats API returned ${statsResponse.status}`);
      const [data, stats] = await Promise.all([response.json(), statsResponse.json()]);
      setDocuments(data.documents || []);
      setDbStats(stats);
    } catch (err) {
      setError(err.message || "Unable to load documents");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadDocuments(); }, []);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return documents;
    return documents.filter(doc =>
      [doc.filename, doc.file_type, doc.status, doc.rag_index_status]
        .some(value => String(value || "").toLowerCase().includes(term))
    );
  }, [documents, search]);

  // The document metadata is the source of truth for upload/index status.
  // The pgvector chunk count can lag briefly after an upload, so do not
  // display a document as pending merely because that aggregate is stale.
  const indexed = documents.filter(d =>
    [d.rag_index_status, d.status].some(value =>
      String(value || "").toLowerCase() === "completed"
    )
  ).length;
  const failed = documents.filter(d => d.rag_index_status === "failed").length;
  const pending = Math.max(0, documents.length - indexed - failed);
  const chunks = dbStats.total_chunks || 0;

  const formatDate = value => {
    if (!value) return "â€”";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
  };

  const formatSize = value => {
    const bytes = Number(value || 0);
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1048576).toFixed(2)} MB`;
  };

  return (
    <div className="kb-page">
      <div className="kb-heading">
        <div>
          <div className="kb-eyebrow">NEXAOPS AI PLATFORM</div>
          <h1>Knowledge Base</h1>
          <p>Manage indexed documents and monitor the knowledge available to RAG Chat.</p>
        </div>
        <button className="kb-refresh" onClick={loadDocuments}>↻ Refresh</button>
      </div>

      <div className="kb-stats">
        <div className="kb-stat"><span>Total documents</span><strong>{documents.length}</strong><small>Uploaded sources</small></div>
        <div className="kb-stat"><span>Indexed documents</span><strong>{indexed}</strong><small>Available for retrieval</small></div>
        <div className="kb-stat"><span>Pending / not indexed</span><strong>{pending}</strong><small>Awaiting index status</small></div>
        <div className="kb-stat"><span>Indexed chunks</span><strong>{chunks.toLocaleString()}</strong><small>{failed} indexing failures</small></div>
      </div>

      <div className="kb-toolbar">
        <div>
          <h2>Document Library</h2>
          <p>Uploaded files and their indexing status</p>
        </div>
        <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search documents..." />
      </div>

      {error && <div className="kb-error">{error}<button onClick={loadDocuments}>Retry</button></div>}
      {loading ? <div className="kb-empty">Loading knowledge base...</div> :
        filtered.length === 0 ? <div className="kb-empty">{documents.length ? "No matching documents found." : "No documents uploaded yet. Upload files from Document Analyzer to add them here."}</div> :
        <div className="kb-table-wrap">
          <table className="kb-table">
            <thead><tr><th>Document</th><th>Type</th><th>Size</th><th>Words</th><th>Index status</th><th>Uploaded</th><th></th></tr></thead>
            <tbody>
              {filtered.map(doc => (
                <tr key={doc.document_id}>
                  <td><strong>{doc.filename || "Untitled document"}</strong><small>{doc.document_id}</small></td>
                  <td>{doc.file_type || "â€”"}</td>
                  <td>{formatSize(doc.file_size_bytes)}</td>
                  <td>{Number(doc.word_count || 0).toLocaleString()}</td>
                  <td><span className={`kb-status ${doc.rag_index_status || "unknown"}`}>{doc.rag_index_status || "unknown"}</span></td>
                  <td>{formatDate(doc.created_at)}</td>
                  <td><button className="kb-view" onClick={async () => {
                    try {
                      const response = await fetch(`${API}/documents/${doc.document_id}`);
                      if (!response.ok) throw new Error("Could not load document details");
                      const result = await response.json();
                      const detail = result.document || result;

                      if (!detail.document_id) {
                        throw new Error("Document details not found");
                      }

                      setSelected(detail);
                    } catch (err) { setError(err.message); }
                  }}>Details</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      }

      {selected && <div className="kb-modal-backdrop" onClick={() => setSelected(null)}>
        <div className="kb-modal" onClick={e => e.stopPropagation()}>
          <div className="kb-modal-head"><div><span>DOCUMENT DETAILS</span><h2>{selected.filename}</h2></div><button onClick={() => setSelected(null)}>Ã—</button></div>
          <div className="kb-detail-grid">
            <div><small>File type</small><strong>{selected.file_type || "â€”"}</strong></div>
            <div><small>File size</small><strong>{formatSize(selected.file_size_bytes)}</strong></div>
            <div><small>Word count</small><strong>{selected.word_count ?? "â€”"}</strong></div>
            <div><small>RAG index status</small><strong>{selected.rag_index_status || "unknown"}</strong></div>
            <div><small>Indexed chunks</small><strong>{selected.rag_indexed_chunks ?? "â€”"}</strong></div>
            <div><small>Uploaded</small><strong>{formatDate(selected.created_at)}</strong></div>
          </div>
          {selected.rag_index_error && <div className="kb-error">{selected.rag_index_error}</div>}
          {selected.summary && <div className="kb-summary"><h3>Document Summary</h3><p>{selected.summary}</p></div>}
          <button className="kb-refresh" onClick={() => setSelected(null)}>Close</button>
        </div>
      </div>}
    </div>
  );
}

