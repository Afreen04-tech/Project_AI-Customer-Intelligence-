import { useState } from "react";
import { Send, Bot, User, LoaderCircle, CheckCircle, AlertCircle } from "lucide-react";
import "./Agent.css";

const API = "https://project-ai-customer-intelligence-tp.vercel.app";


function parseCustomerRecords(results, question = "") {
  if (!Array.isArray(results)) return [];

  const records = [];

  for (const result of results) {
    const content = String(result.content || "");
    const blocks = content.split(/Customer Name\s*:/i).slice(1);

    for (const block of blocks) {
      const get = (pattern) => {
        const match = block.match(pattern);
        return match ? match[1].trim() : "";
      };

      const record = {
        name: (block.match(/^\s*(.*?)\s+Customer ID\s*:/i)?.[1] || "").replace(/^(Customer Purchase Report|NexaOps AI Customer Support Report|NexaOps Customer Purchase Report)\s*/i, "").trim(),
        id: get(/Customer ID\s*:\s*([A-Z0-9_-]+)/i),
        product: get(/Product(?:\s+Purchased)?\s*:\s*(.*?)(?=\s+(?:Purchase Amount|Amount|Issue|Date|Payment Status|Delivery Status|Email|Phone|Customer ID)\s*:|$)/i),
        amount: get(/(?:Purchase Amount|Amount)\s*:\s*(?:INR|₹)?\s*([\d,]+(?:\.\d+)?)/i),
        date: get(/Purchase Date\s*:\s*([^\r\n]+)/i),
        payment: get(/Payment Status\s*:\s*([^\r\n]+)/i),
        delivery: get(/Delivery Status\s*:\s*([^\r\n]+)/i),
        issue: get(/Issue\s*:\s*([^\r\n]+)/i),
        source: result.source_file || "Knowledge Base"
      };

      if (!record.name || !record.id) continue;

      const duplicate = records.some(
        item => item.id === record.id && item.name.toLowerCase() === record.name.toLowerCase()
      );

      if (!duplicate) records.push(record);
    }
  }

  const names = question.match(/[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+/g) || [];
  const requestedName = names.length ? names[names.length - 1].toLowerCase() : "";

  if (requestedName) {
    const matching = records.filter(
      item => item.name.toLowerCase() === requestedName
    );
    if (matching.length) return matching;
  }

  return records;
}

export default function Agent() {
  const [message, setMessage] = useState("");
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  async function sendMessage() {
    if (!message.trim() || loading) return;

    const currentMessage = message.trim();
    setMessage("");
    setMessages(prev => [...prev, { role: "user", content: currentMessage }]);
    setLoading(true);

    try {
      const response = await fetch(`${API}/agent/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: currentMessage,
          conversation_id: conversationId
        })
      });

      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Agent request failed.");

      setConversationId(data.conversation_id);
      setMessages(prev => [...prev, {
        role: "assistant",
        content: data.result,
        question: currentMessage,
        steps: data.steps || [],
        status: data.status
      }]);
    } catch (error) {
      setMessages(prev => [...prev, { role: "error", content: error.message }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="agent-page">
      <div className="agent-header">
        <div>
          <span className="agent-eyebrow">NEXAOPS AI PLATFORM</span>
          <h2>AI Operations Agent</h2>
          <p>Automate business operations with controlled AI tools.</p>
        </div>
        <span className="agent-status"><span /> Agent API</span>
      </div>

      <div className="agent-chat-panel">
        <div className="agent-chat-heading">
          <Bot size={21} />
          <div>
            <strong>Operations Assistant</strong>
            <small>Business intelligence and workflow automation</small>
          </div>
        </div>

        <div className="agent-messages">
          {messages.length === 0 && (
            <div className="agent-welcome">
              <Bot size={36} />
              <h3>How can I help with operations?</h3>
              <p>Ask about customer purchases, documents, predictions or reports.</p>
            </div>
          )}

          {messages.map((item, index) => (
            <div className={`agent-message ${item.role}`} key={index}>
              <div className="agent-message-icon">
                {item.role === "user" ? <User size={17} /> :
                 item.role === "error" ? <AlertCircle size={17} /> :
                 <Bot size={17} />}
              </div>
              <div className="agent-message-body">
                {item.role === "assistant" && typeof item.content === "object" ? (
                  <>
                    {Array.isArray(item.content) ? (
                      <div className="agent-record-list">
                        {parseCustomerRecords(item.content, item.question).length > 0 ? (
                          parseCustomerRecords(item.content, item.question).map((record, recordIndex) => (
                            <div className="agent-customer-record" key={`${record.id}-${recordIndex}`}>
                              <strong>{record.name}</strong>
                              <div>Customer ID: {record.id}</div>
                              {record.product && <div>Product: {record.product}</div>}
                              {record.amount && <div>Purchase Amount: ?{record.amount}</div>}
                              {record.date && <div>Purchase Date: {record.date}</div>}
                              {record.payment && <div>Payment Status: {record.payment}</div>}
                              {record.delivery && <div>Delivery Status: {record.delivery}</div>}
                              {record.issue && <div>Issue: {record.issue}</div>}
                              <small>Source: {record.source}</small>
                            </div>
                          ))
                        ) : (
                          <div className="agent-result">No structured customer records were found in the retrieved documents.</div>
                        )}
                      </div>
                    ) : (
                      <div className="agent-result">
                        {item.content.message ||
                         (item.content.status === "approval_required"
                           ? "This operation is waiting for approval."
                           : JSON.stringify(item.content, null, 2))}
                      </div>
                    )}
                    {item.steps?.map((step, stepIndex) => (
                      <div className="agent-step" key={stepIndex}>
                        <CheckCircle size={15} />
                        <span>{step.type}: {step.content}</span>
                      </div>
                    ))}
                    <small className="agent-result-status">Status: {item.status}</small>
                  </>
                ) : (
                  <div className="agent-result">{item.content}</div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="agent-loading">
              <LoaderCircle size={17} />
              Agent is processing your request...
            </div>
          )}
        </div>

        <div className="agent-input-area">
          <textarea
            value={message}
            onChange={event => setMessage(event.target.value)}
            onKeyDown={event => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                sendMessage();
              }
            }}
            placeholder="Ask your operations assistant..."
            rows={2}
          />
          <button onClick={sendMessage} disabled={loading || !message.trim()}>
            <Send size={17} /> Send
          </button>
        </div>
        <small className="agent-input-note">
          Verify AI-generated results before business decisions.
        </small>
      </div>
    </div>
  );
}



