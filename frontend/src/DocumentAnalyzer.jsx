
import React, { useEffect, useState } from "react";
import "./DocumentAnalyzer.css";

const API = `${(import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "")}/documents`;

export default function DocumentAnalyzer({ onUploadComplete }) {
  const [documents, setDocuments] = useState([]);
  const [selected, setSelected] = useState(null);
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [search, setSearch] = useState("");

  async function loadDocuments() {
    setLoading(true);

    try {
      const response = await fetch(API);

      if (!response.ok) {
        throw new Error("Unable to load documents");
      }

      const data = await response.json();
      setDocuments(Array.isArray(data.documents) ? data.documents : []);
    } catch (err) {
      setError(err.message || "Unable to load documents");
    } finally {
      setLoading(false);
    }
  }

  async function loadDetails(id) {
    if (!id) {
      setError("Invalid document ID");
      return;
    }

    setError("");

    try {
      const response = await fetch(`${API}/${encodeURIComponent(id)}`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load document");
      }

      const documentData = data.document || data;

      if (!documentData.document_id) {
        throw new Error("Document details are missing an ID");
      }

      setSelected(documentData);
    } catch (err) {
      setError(err.message || "Unable to load document details");
    }
  }

  async function uploadDocument(event) {
    event.preventDefault();

    if (!file) {
      setError("Please select a PDF, DOCX or TXT file.");
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError("File size must be below 10 MB.");
      return;
    }

    setUploading(true);
    setError("");
    setMessage("");

    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(`${API}/upload`, {
        method: "POST",
        body: formData
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Upload failed");
      }

      const uploadedDocument = data.document || data;
      const uploadedId = uploadedDocument.document_id || data.document_id;

      setMessage("Document uploaded successfully.");
      setFile(null);
      event.target.reset();

      await loadDocuments();
      onUploadComplete?.();

      if (uploadedId) {
        await loadDetails(uploadedId);
      } else {
        setMessage("Upload successful. Select the document from history to view its details.");
      }
    } catch (err) {
      setError(err.message || "Document upload failed");
    } finally {
      setUploading(false);
    }
  }

  useEffect(() => {
    loadDocuments();
  }, []);

  const filteredDocuments = documents.filter((doc) =>
    (doc.filename || "").toLowerCase().includes(search.toLowerCase())
  );

  const entities = selected?.entities || {};
  const customers = Array.isArray(selected?.customers)
    ? selected.customers
    : [];

  const entityTypes = [
    { key: "emails", label: "Email Addresses" },
    { key: "phone_numbers", label: "Phone Numbers" },
    { key: "dates", label: "Dates" }
  ];

  return (
    <div className="doc-page">
      <div className="doc-heading">
        <div>
          <span className="doc-eyebrow">NEXAOPS AI PLATFORM</span>
          <h1>Document Analyzer</h1>
          <p>Upload, analyze and explore your enterprise documents.</p>
        </div>

        
      </div>

      {error && (
        <div className="doc-alert doc-error">
          {error}
        </div>
      )}

      {message && (
        <div className="doc-alert doc-success">
          {message}
        </div>
      )}

      <div className="doc-upload-card">
        <div className="doc-upload-icon">↑</div>

        <div>
          <h2>Upload a document</h2>
          <p>
            Supported formats: PDF, DOCX and TXT · Maximum size: 10 MB
          </p>
        </div>

        <form onSubmit={uploadDocument} className="doc-upload-form">
          <input
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={(event) =>
              setFile(event.target.files?.[0] || null)
            }
          />

          <button type="submit" disabled={uploading}>
            {uploading ? "Analyzing..." : "Upload & Analyze"}
          </button>
        </form>

        {file && (
          <div className="doc-selected-file">
            Selected: {file.name}
          </div>
        )}
      </div>

      <div className="doc-stats">
        <div className="doc-stat-card">
          <span>Total Documents</span>
          <strong>{documents.length}</strong>
        </div>

        <div className="doc-stat-card">
          <span>Completed</span>
          <strong>
            {documents.filter((doc) => doc.status === "completed").length}
          </strong>
        </div>

        <div className="doc-stat-card">
          <span>Supported Formats</span>
          <strong>03</strong>
        </div>
      </div>

      <div className="doc-workspace">
        <section className="doc-history">
          <div className="doc-section-heading">
            <h2>Document History</h2>
            <span>{filteredDocuments.length} files</span>
          </div>

          <input
            className="doc-search"
            placeholder="Search documents..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />

          {loading ? (
            <p className="doc-muted">Loading documents...</p>
          ) : filteredDocuments.length === 0 ? (
            <div className="doc-empty">
              <span>▤</span>
              <p>No documents found.</p>
              <small>Upload a document to get started.</small>
            </div>
          ) : (
            <div className="doc-list">
              {filteredDocuments.map((doc) => (
                <button
                  type="button"
                  key={doc.document_id}
                  className={`doc-list-item ${
                    selected?.document_id === doc.document_id ? "active" : ""
                  }`}
                  onClick={() => loadDetails(doc.document_id)}
                >
                  <span className="doc-file-icon">▤</span>

                  <span className="doc-file-info">
                    <strong>{doc.filename}</strong>
                    <small>{doc.file_type || "Document"}</small>
                  </span>

                  <span className="doc-file-status">
                    {doc.status || "Processed"}
                  </span>
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="doc-details">
          {!selected ? (
            <div className="doc-empty doc-details-empty">
              <span>▤</span>
              <h2>Select a document</h2>
              <p>
                Choose a document from history to view its analysis.
              </p>
            </div>
          ) : (
            <>
              <div className="doc-section-heading">
                <div>
                  <span className="doc-eyebrow">DOCUMENT REPORT</span>
                  <h2>{selected.filename}</h2>
                </div>

                <span className="doc-completed">
                  {selected.status || "Completed"}
                </span>
              </div>

              <div className="doc-metrics">
                <div>
                  <span>File Type</span>
                  <strong>{selected.file_type || "—"}</strong>
                </div>

                <div>
                  <span>Word Count</span>
                  <strong>{selected.word_count ?? "—"}</strong>
                </div>

                <div>
                  <span>Characters</span>
                  <strong>{selected.character_count ?? "—"}</strong>
                </div>

                <div>
                  <span>Total Customers</span>
                  <strong>{selected.total_customers ?? customers.length}</strong>
                </div>
              </div>

              <div className="doc-report-section">
                <h3>Extracted Customer Records ({customers.length})</h3>

                {customers.length > 0 ? (
                  <div style={{ overflowX: "auto", width: "100%" }}>
                    <table style={{ width: "100%", borderCollapse: "collapse", minWidth: "850px" }}>
                      <thead>
                        <tr>
                          {["Customer ID", "Customer Name", "Email", "Phone", "Product", "Amount", "Issue", "Date"].map((heading) => (
                            <th key={heading} style={{ textAlign: "left", padding: "12px 10px", borderBottom: "1px solid #e5e7eb", whiteSpace: "nowrap" }}>
                              {heading}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {customers.map((customer, index) => (
                          <tr key={customer.customer_id || index}>
                            <td style={{ padding: "12px 10px", borderBottom: "1px solid #e5e7eb" }}>{customer.customer_id || "—"}</td>
                            <td style={{ padding: "12px 10px", borderBottom: "1px solid #e5e7eb" }}>{customer.customer_name || "—"}</td>
                            <td style={{ padding: "12px 10px", borderBottom: "1px solid #e5e7eb" }}>{customer.email || "—"}</td>
                            <td style={{ padding: "12px 10px", borderBottom: "1px solid #e5e7eb" }}>{customer.phone || "—"}</td>
                            <td style={{ padding: "12px 10px", borderBottom: "1px solid #e5e7eb" }}>{customer.product || "—"}</td>
                            <td style={{ padding: "12px 10px", borderBottom: "1px solid #e5e7eb" }}>{customer.amount ? `₹${Number(String(customer.amount).replace(/[^0-9.-]/g, "")).toLocaleString("en-IN")}` : "—"}</td>
                            <td style={{ padding: "12px 10px", borderBottom: "1px solid #e5e7eb" }}>{customer.issue || "—"}</td>
                            <td style={{ padding: "12px 10px", borderBottom: "1px solid #e5e7eb", whiteSpace: "nowrap" }}>{customer.date || "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p>No customer records detected in this document.</p>
                )}
              </div>

              <div className="doc-report-section">
                <h3>Document Summary</h3>
                <p>
                  {selected.summary || "No summary available."}
                </p>
              </div>

              <div className="doc-report-section">
                <h3>Extracted Entities</h3>

                <div className="doc-entity-grid">
                  {entityTypes.map((type) => {
                    const values = entities[type.key] || [];

                    return (
                      <div className="doc-entity-card" key={type.key}>
                        <span>{type.label}</span>

                        {Array.isArray(values) && values.length > 0 ? (
                          values.map((value, index) => (
                            <strong key={`${type.key}-${index}`}>
                              {String(value)}
                            </strong>
                          ))
                        ) : (
                          <small>None detected</small>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="doc-report-section">
                <h3>Extracted Text</h3>

                <pre className="doc-extracted-text">
                  {selected.extracted_text || "No extracted text available."}
                </pre>
              </div>

              <p className="doc-note">
                Summary and entity extraction are rule-based backend outputs.
                They are not generated by an external LLM.
              </p>
            </>
          )}
        </section>
      </div>
    </div>
  );
}



