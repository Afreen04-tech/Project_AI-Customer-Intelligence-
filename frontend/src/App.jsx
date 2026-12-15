import { Home, LayoutDashboard, Users, Ticket, FileSearch, Database, MessageSquare, Bot, ClipboardCheck, ChartNoAxesCombined } from "lucide-react";

import React, { useEffect, useMemo, useState } from "react";
import "./App.css";
import DocumentAnalyzer from "./DocumentAnalyzer";
import KnowledgeBase from "./KnowledgeBase";
import Agent from "./Agent";
import ApprovalsAudit from "./ApprovalsAudit";

const BACKEND_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
const API_URL = `${BACKEND_URL}/dashboard`;

const menuGroups = [
  {
    label: "WORKSPACE",
    items: [
      { name: "Enterprise Home", icon: "home" },
      { name: "Dashboard", icon: "layout-dashboard" },
      { name: "Customers", icon: "users" },
      { name: "Ticket Intelligence", icon: "ticket" }
    ]
  },
  {
    label: "AI PLATFORM",
    items: [
      { name: "Document Analyzer", icon: "file-search" },
      { name: "Knowledge Base", icon: "database" },
      { name: "RAG Chat", icon: "message-square" },
      { name: "AI Operations Agent", icon: "bot" }
    ]
  },
  {
    label: "GOVERNANCE",
    items: [
      { name: "Approvals & Audit", icon: "clipboard-check" },
      { name: "Analytics Reports", icon: "chart-no-axes-combined" }
    ]
  }
];


const sidebarIcons = {
  home: Home,
  "layout-dashboard": LayoutDashboard,
  users: Users,
  ticket: Ticket,
  "file-search": FileSearch,
  database: Database,
  "message-square": MessageSquare,
  bot: Bot,
  "clipboard-check": ClipboardCheck,
  "chart-no-axes-combined": ChartNoAxesCombined
};
const fallbackCharts = [
  { title: "Monthly Revenue Trend", image: "01_monthly_revenue_trend.png", folder: "eda", category: "EDA" },
  { title: "Revenue by Product", image: "02_revenue_by_product.png", folder: "eda", category: "EDA" },
  { title: "Churn Distribution", image: "03_churn_distribution.png", folder: "eda", category: "EDA" },
  { title: "Customer Age Distribution", image: "04_customer_age_histogram.png", folder: "eda", category: "EDA" },
  { title: "Tenure vs Total Spend", image: "05_tenure_vs_total_spend.png", folder: "eda", category: "EDA" },
  { title: "Revenue Model Comparison", image: "06_revenue_model_comparison.png", folder: "ml", category: "Machine Learning" },
  { title: "Churn Model Comparison", image: "07_churn_model_comparison.png", folder: "ml", category: "Machine Learning" },
  { title: "Customer Segment Distribution", image: "08_customer_segment_distribution.png", folder: "ml", category: "Machine Learning" }
];

function getValue(object, keys, fallback = null) {
  if (!object || typeof object !== "object") return fallback;

  const normalized = Object.keys(object).reduce((result, key) => {
    result[key.toLowerCase().replace(/[^a-z0-9]/g, "")] = object[key];
    return result;
  }, {});

  for (const key of keys) {
    const value = normalized[key.toLowerCase().replace(/[^a-z0-9]/g, "")];
    if (value !== undefined && value !== null && value !== "") return value;
  }

  return fallback;
}

function asNumber(value) {
  if (value === null || value === undefined || value === "") return null;

  const parsed = Number(
    String(value).replace(/,/g, "").replace(/[?$%]/g, "")
  );

  return Number.isFinite(parsed) ? parsed : null;
}

function formatNumber(value) {
  const number = asNumber(value);

  return number === null
    ? "-"
    : number.toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

function formatCurrency(value) {
  const number = asNumber(value);

  return number === null
    ? "-"
    : `?${number.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

function formatPercent(value) {
  const number = asNumber(value);

  if (number === null) return "-";

  return `${(number > 1 ? number : number * 100).toFixed(1)}%`;
}

function getInitials(name) {
  if (!name) return "CU";

  return String(name)
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map(part => part[0])
    .join("")
    .toUpperCase();
}

function StatCard({ label, value, detail, icon, tone = "blue" }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${tone}`}>{icon}</div>

      <div className="stat-content">
        <span className="stat-label">{label}</span>
        <strong>{value}</strong>
        <span className="stat-detail">{detail}</span>
      </div>
    </div>
  );
}

function SectionTitle({ eyebrow, title, description, action }) {
  return (
    <div className="section-title">
      <div>
        {eyebrow && <div className="eyebrow">{eyebrow}</div>}
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>

      {action}
    </div>
  );
}

function ChartCard({ chart }) {
  const [failed, setFailed] = useState(false);
  const [useStatic, setUseStatic] = useState(false);

  const chartFile = chart.filename || chart.image;

  const backendUrl = chart.url
    ? (
        chart.url.startsWith("http")
          ? chart.url
          : `${BACKEND_URL}${chart.url}`
      )
    : `${BACKEND_URL}/charts/${chart.folder || (String(chart.category).toLowerCase().includes("machine") ? "ml" : "eda")}/${chartFile}`;

  // Copies in frontend/public/charts ship with the static site, unlike files
  // generated into backend/data/reports/figures on the serverless filesystem.
  const staticUrl = chartFile
    ? `${import.meta.env.BASE_URL}charts/${chartFile}`
    : null;

  const primaryUrl = chart.url ? backendUrl : (staticUrl || backendUrl);
  const imageSrc = useStatic && staticUrl ? staticUrl : primaryUrl;

  function handleImageError() {
    if (!useStatic && staticUrl && primaryUrl !== staticUrl) {
      setUseStatic(true);
      return;
    }

    setFailed(true);
  }

  return (
    <div className="chart-card">
      <div className="chart-card-heading">
        <div>
          <span className="chart-category">
            {chart.category || "ANALYTICS"}
          </span>

          <h3>{chart.title || chart.filename || chart.image}</h3>
        </div>

        <span className="chart-menu">...</span>
      </div>

      <div className="chart-image-wrap">
        {failed ? (
          <div className="chart-fallback">
            <span></span>
            <p>Chart image unavailable</p>
            <small>Check the backend chart file path.</small>
          </div>
        ) : (
          <img
            src={imageSrc}
            alt={chart.title || "Analytics chart"}
            onError={handleImageError}
          />
        )}
      </div>
    </div>
  );
}

function CustomerCard({ customer }) {
  const name = getValue(
    customer,
    ["customer_name", "name", "full_name"],
    "Customer"
  );

  const id = getValue(customer, ["customer_id", "id"], "-");

  const location = getValue(
    customer,
    ["location", "city", "address"],
    "Location unavailable"
  );

  const age = getValue(customer, ["age"], "-");

  const revenue = getValue(
    customer,
    ["total_revenue", "revenue", "total_spend"],
    null
  );

  const purchases = getValue(
    customer,
    ["total_purchases", "purchases", "total_transactions"],
    "-"
  );

  const churn = String(
    getValue(customer, ["churn", "churn_status", "is_churn"], "0")
  ).toLowerCase();

  const isChurn = ["1", "true", "yes", "churn", "high"].includes(churn);

  return (
    <div className="customer-card">
      <div className="customer-card-top">
        <div className="customer-avatar">{getInitials(name)}</div>

        <span className={`risk-pill ${isChurn ? "risk-high" : "risk-low"}`}>
          {isChurn ? "Churn flagged" : "Active"}
        </span>
      </div>

      <h3>{name}</h3>
      <p className="customer-id">{id}</p>

      <div className="customer-location"> {location}</div>

      <div className="customer-divider" />

      <div className="customer-metrics">
        <div>
          <span>Revenue</span>
          <strong>
            {revenue === null ? "-" : formatCurrency(revenue)}
          </strong>
        </div>

        <div>
          <span>Purchases</span>
          <strong>{formatNumber(purchases)}</strong>
        </div>

        <div>
          <span>Age</span>
          <strong>{formatNumber(age)}</strong>
        </div>
      </div>
    </div>
  );
}

function DataTable({ customers }) {
  if (!customers.length) {
    return (
      <div className="empty-state">
        No customer records are available from the backend.
      </div>
    );
  }

  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Customer</th>
            <th>Age</th>
            <th>Location</th>
            <th>Monthly income</th>
            <th>Purchases</th>
            <th>Total revenue</th>
            <th>Status</th>
          </tr>
        </thead>

        <tbody>
          {customers.map((customer, index) => {
            const name = getValue(
              customer,
              ["customer_name", "name", "full_name"],
              "Customer"
            );

            const id = getValue(
              customer,
              ["customer_id", "id"],
              `Record ${index + 1}`
            );

            const churn = String(
              getValue(customer, ["churn", "churn_status", "is_churn"], "0")
            ).toLowerCase();

            const isChurn = ["1", "true", "yes", "churn", "high"].includes(churn);

            return (
              <tr key={`${id}-${index}`}>
                <td>
                  <div className="table-customer">
                    <span className="mini-avatar">{getInitials(name)}</span>

                    <span>
                      <strong>{name}</strong>
                      <small>{id}</small>
                    </span>
                  </div>
                </td>

                <td>{formatNumber(getValue(customer, ["age"]))}</td>

                <td>{getValue(customer, ["location", "city"], "-")}</td>

                <td>
                  {formatCurrency(
                    getValue(customer, ["monthly_income", "income"])
                  )}
                </td>

                <td>
                  {formatNumber(
                    getValue(customer, ["total_purchases", "total_transactions"])
                  )}
                </td>

                <td>
                  {formatCurrency(
                    getValue(customer, ["total_revenue", "revenue"])
                  )}
                </td>

                <td>
                  <span className={`risk-pill ${isChurn ? "risk-high" : "risk-low"}`}>
                    {isChurn ? "Churn flagged" : "Active"}
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function ReportPanel({ reports }) {
  const entries = Object.entries(reports || {});

  if (!entries.length) {
    return (
      <div className="empty-state">
        No model reports were returned by the backend yet.
      </div>
    );
  }

  return (
    <div className="report-grid">
      {entries.map(([name, report]) => (
        <div className="report-card" key={name}>
          <div className="report-icon"></div>

          <div className="report-info">
            <h3>{name.replace(/_/g, " ")}</h3>
            <p>
              {report && typeof report === "object"
                ? "Model report available"
                : "Report data available"}
            </p>
          </div>

          <details>
            <summary>View details</summary>
            <pre>{JSON.stringify(report, null, 2)}</pre>
          </details>
        </div>
      ))}
    </div>
  );
}

function EnterpriseHome({ dashboard, customers, charts, reports, onNavigate }) {
  const customerCount = dashboard?.customer_count ?? customers.length;
  const chartCount = 8;
  const reportCount = Object.keys(reports || {}).length;

  return (
    <>
      <div className="hero-panel">
        <div className="hero-copy">
          <div className="hero-kicker">
            <span className="live-dot" />
            ENTERPRISE AI PLATFORM
          </div>

          <h1>Intelligence that moves your business forward.</h1>

          <p>
            One workspace for customer intelligence, operational analytics,
            and AI-powered decision support.
          </p>

          <button
            className="primary-button"
            onClick={() => onNavigate("Dashboard")}
          >
            Explore dashboard <span></span>
          </button>
        </div>

        <div className="hero-art" aria-hidden="true">
          <div className="orb orb-one" />
          <div className="orb orb-two" />
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="hero-core">
            N<span>AI</span>
          </div>
          <div className="floating-chip chip-one"> AI insights</div>
          <div className="floating-chip chip-two"> Data intelligence</div>
        </div>
      </div>

      <div className="section-title home-section-title">
        <div>
          <div className="eyebrow">YOUR WORKSPACE</div>
          <h2>Enterprise overview</h2>
          <p>
            A snapshot of the data and intelligence available in your platform.
          </p>
        </div>

        <span className="updated-label">Live backend data</span>
      </div>

      <div className="stats-grid">
        <StatCard
          label="Total customers"
          value={formatNumber(customerCount)}
          detail="Customer 360 records"
          icon=""
          tone="blue"
        />

        <StatCard
          label="Analytics charts"
          value={formatNumber(chartCount)}
          detail="Available visual reports"
          icon=""
          tone="purple"
        />

        <StatCard
          label="Model reports"
          value={formatNumber(reportCount)}
          detail="Backend report files"
          icon=""
          tone="green"
        />

        <StatCard
          label="Platform status"
          value="Connected"
          detail="Dashboard API responding"
          icon=""
          tone="orange"
        />
      </div>

      <div className="home-bottom-grid">
        <div className="content-card focus-card">
          <div className="card-heading">
            <div>
              <span className="eyebrow">PLATFORM MODULES</span>
              <h3>Explore your AI workspace</h3>
            </div>
          </div>

          <div className="module-list">
            {[
              ["Customers", "Explore customer profiles and customer-level metrics.", ""],
              ["Ticket Intelligence", "Review support classification and ticket insights.", ""],
              ["RAG Chat", "Ask questions over your connected knowledge base.", ""],
              ["Analytics Reports", "Review EDA charts and machine learning reports.", ""]
            ].map(([name, description, icon]) => (
              <button
                className="module-row"
                key={name}
                onClick={() => onNavigate(name)}
              >
                <span className="module-icon">{icon}</span>

                <span className="module-text">
                  <strong>{name}</strong>
                  <small>{description}</small>
                </span>

                <span className="module-arrow"></span>
              </button>
            ))}
          </div>
        </div>

        <div className="content-card insight-card">
          <span className="eyebrow">PLATFORM NOTE</span>
          <div className="insight-symbol"></div>
          <h3>Build decisions on reliable data.</h3>
          <p>
            Model performance and customer insights should be validated with
            representative real-world data before operational use.
          </p>
          <div className="insight-foot">
            NEXAOPS AI <span></span> CUSTOMER INTELLIGENCE
          </div>
        </div>
      </div>
    </>
  );
}

function App() {
  const [activePage, setActivePage] = useState("Enterprise Home");
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [dashboardRefresh, setDashboardRefresh] = useState(0);
  const [ragQuestion, setRagQuestion] = useState("");
  const [ragMessages, setRagMessages] = useState([]);
  const [ragLoading, setRagLoading] = useState(false);
  const [ragError, setRagError] = useState("");

  useEffect(() => {
    let mounted = true;

    async function loadDashboard() {
      try {
        const response = await fetch(API_URL);

        if (!response.ok) {
          throw new Error(`Backend returned ${response.status}`);
        }

        const data = await response.json();

        if (mounted) {
          setDashboard(data);
          setError("");
        }
      } catch (err) {
        if (mounted) {
          setError(err.message || "Could not connect to backend");
        }
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    }

    loadDashboard();

    return () => {
      mounted = false;
    };
  }, [dashboardRefresh]);

  const customers = useMemo(() => {
    if (Array.isArray(dashboard?.customers)) return dashboard.customers;
    if (Array.isArray(dashboard?.customer_preview)) return dashboard.customer_preview;
    if (Array.isArray(dashboard?.customers_preview)) return dashboard.customers_preview;

    return [];
  }, [dashboard]);

  const charts = useMemo(() => {
    if (Array.isArray(dashboard?.charts) && dashboard.charts.length) {
      return dashboard.charts;
    }

    return fallbackCharts;
  }, [dashboard]);

  const reports = dashboard?.reports || {};

  const filteredCustomers = useMemo(() => {
    const query = search.trim().toLowerCase();

    if (!query) return customers;

    return customers.filter(customer =>
      JSON.stringify(customer).toLowerCase().includes(query)
    );
  }, [customers, search]);

  const edaCharts = charts.filter(chart => {
    const title = String(chart.title || "").toLowerCase();

    return (
      title.includes("monthly revenue trend") ||
      title.includes("revenue by product") ||
      title.includes("churn distribution") ||
      title.includes("revenue by customer") ||
      title.includes("tenure vs total spend")
    );
  });

  const mlCharts = charts.filter(chart => {
    const title = String(chart.title || "").toLowerCase();

    return (
      title.includes("revenue model comparison") ||
      title.includes("churn model comparison") ||
      title.includes("customer segment distribution")
    );
  });

  const allCharts = [...edaCharts, ...mlCharts];

  async function sendRagMessage() {
    const question = ragQuestion.trim();

    if (!question || ragLoading) return;

    setRagMessages(previous => [
      ...previous,
      { role: "user", content: question }
    ]);

    setRagQuestion("");
    setRagLoading(true);
    setRagError("");

    try {
      const response = await fetch(`${BACKEND_URL}/rag/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          question,
          limit: 5
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "RAG request failed");
      }

      setRagMessages(previous => [
        ...previous,
        {
          role: "assistant",
          content: data.answer,
          sources: data.sources || [],
          answerType: data.answer_type || "extractive"
        }
      ]);
    } catch (err) {
      setRagError(err.message || "Could not connect to RAG API");
    } finally {
      setRagLoading(false);
    }
  }
  function navigate(page) {
    setActivePage(page);
    setSearch("");
  }

  function renderPage() {
    if (loading && !dashboard) {
      return (
        <div className="loading-panel">
          <div className="loader" />
          <h3>Loading your workspace</h3>
          <p>Connecting to NexaOps AI services...</p>
        </div>
      );
    }

    switch (activePage) {
      case "Enterprise Home":
        return (
          <EnterpriseHome
            dashboard={dashboard}
            customers={customers}
            charts={charts}
            reports={reports}
            onNavigate={navigate}
          />
        );

      case "Dashboard":
        return (
          <>
            <SectionTitle
              eyebrow="OVERVIEW"
              title="Business dashboard"
              description="Monitor customer data, analytics and machine learning outputs."
            />

            <div className="stats-grid">
              <StatCard
                label="Total customers"
                value={formatNumber(dashboard?.customer_count ?? customers.length)}
                detail="Customer records"
                icon=""
              />

              <StatCard
                label="Analytics charts"
                value={formatNumber(allCharts.length)}
                detail="EDA and ML visualizations"
                icon=""
                tone="purple"
              />

              <StatCard
                label="Model reports"
                value={formatNumber(Object.keys(reports).length)}
                detail="Available report files"
                icon=""
                tone="green"
              />

              <StatCard
                label="API status"
                value={error ? "Offline" : "Connected"}
                detail={error ? "Check backend service" : "Dashboard endpoint active"}
                icon=""
                tone="orange"
              />
            </div>

            <SectionTitle
              eyebrow="DATA VISUALIZATION"
              title="Business performance"
              description="Explore the latest available analytics charts."
            />

            <div className="charts-grid">
              {allCharts.map((chart, index) => (
                <ChartCard
                  chart={chart}
                  key={`${chart.title}-${index}`}
                />
              ))}
            </div>

            <div className="content-card dashboard-note">
              <strong>Data validation reminder</strong>
              <p>
                These model outputs should be interpreted in the context of
                the dataset and validated before production decisions.
              </p>
            </div>
          </>
        );

      case "Customers":
        return (
          <>
            <SectionTitle
              eyebrow="CUSTOMER 360"
              title="Customer intelligence"
              description="Understand customer profiles, engagement and churn indicators."
            />

            <div className="stats-grid">
              <StatCard
                label="Total records"
                value={formatNumber(dashboard?.customer_count ?? customers.length)}
                detail="Available customer records"
                icon=""
              />

              <StatCard
                label="Records displayed"
                value={formatNumber(filteredCustomers.length)}
                detail="Matching current search"
                icon=""
                tone="purple"
              />

              <StatCard
                label="Customer fields"
                value={formatNumber(
                  dashboard?.customer_columns?.length ||
                  (customers[0] ? Object.keys(customers[0]).length : 0)
                )}
                detail="Available data attributes"
                icon=""
                tone="green"
              />

              <StatCard
                label="Data source"
                value="Customer 360"
                detail="Processed customer dataset"
                icon=""
                tone="orange"
              />
            </div>

            <div className="customer-toolbar">
              <div>
                <h3>Customer profiles</h3>
                <p>Search and explore customer-level information.</p>
              </div>

              <div className="search-box">
                <span></span>
                <input
                  value={search}
                  onChange={event => setSearch(event.target.value)}
                  placeholder="Search customers..."
                />
              </div>
            </div>

            {filteredCustomers.length ? (
              <div className="customer-grid">
                {filteredCustomers.slice(0, 12).map((customer, index) => (
                  <CustomerCard
                    customer={customer}
                    key={`${getValue(customer, ["customer_id", "id"], index)}-${index}`}
                  />
                ))}
              </div>
            ) : (
              <div className="empty-state">
                {customers.length
                  ? "No customers match your search."
                  : "No customer records are available. Check the /dashboard API response."}
              </div>
            )}

            <div className="content-card table-card">
              <div className="card-heading">
                <div>
                  <h3>Customer data table</h3>
                  <p>Detailed customer-level data from the backend.</p>
                </div>
              </div>

              <DataTable customers={filteredCustomers.slice(0, 100)} />
            </div>
          </>
        );

      case "Ticket Intelligence": {
        const classification = reports.ticket_classification_report || {};
        const category = classification.category || {};
        const priority = classification.priority || {};
        const sentiment = classification.sentiment || {};
        const distilbert = reports.distilbert_report || {};
        const pytorch = reports.pytorch_report || {};
        const word2vec = reports.word2vec_report || {};
        const entities = Array.isArray(reports.ticket_entities) ? reports.ticket_entities : [];
        const extractedCount = entities.filter(item => Array.isArray(item.entities) && item.entities.length > 0).length;

        const percent = value =>
          typeof value === "number" ? `${(value * 100).toFixed(2)}%` : "-";

        return (
          <>
            <SectionTitle
              eyebrow="SUPPORT OPERATIONS"
              title="Ticket intelligence"
              description="Explore ticket classification, priority prediction, sentiment analysis and NLP model performance."
            />

            <div className="stats-grid">
              <StatCard label="Category accuracy" value={percent(category.accuracy)} detail="TF-IDF + Logistic Regression" />
              <StatCard label="Priority accuracy" value={percent(priority.accuracy)} detail="Priority prediction" tone="purple" />
              <StatCard label="Sentiment accuracy" value={percent(sentiment.accuracy)} detail="Sentiment classification" tone="green" />
              <StatCard label="DistilBERT accuracy" value={percent(distilbert.accuracy)} detail="Transformer classification" tone="orange" />
            </div>

            <div className="content-card">
              <div className="card-heading">
                <div>
                  <h3>Classification performance</h3>
                  <p>Accuracy and weighted F1 scores from the backend evaluation reports.</p>
                </div>
              </div>
              <div className="report-grid">
                {[
                  ["Category", category],
                  ["Priority", priority],
                  ["Sentiment", sentiment]
                ].map(([name, data]) => (
                  <div className="report-card" key={name}>
                    <div className="report-info">
                      <h3>{name}</h3>
                      <p>Accuracy: {percent(data.accuracy)}</p>
                      <p>Weighted F1: {percent(data.weighted_f1)}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="content-card">
              <div className="card-heading">
                <div>
                  <h3>Model comparison</h3>
                  <p>Performance of the available ticket classification models.</p>
                </div>
              </div>
              <div className="report-grid">
                <div className="report-card">
                  <div className="report-info">
                    <h3>TF-IDF + Logistic Regression</h3>
                    <p>Accuracy: {percent(category.accuracy)}</p>
                    <p>Weighted F1: {percent(category.weighted_f1)}</p>
                    <p>Category classification baseline</p>
                  </div>
                </div>
                <div className="report-card">
                  <div className="report-info">
                    <h3>DistilBERT</h3>
                    <p>Accuracy: {percent(distilbert.accuracy)}</p>
                    <p>Weighted F1: {percent(distilbert.weighted_f1)}</p>
                    <p>Training samples: {distilbert.training_samples ?? "-"}</p>
                    <p>Testing samples: {distilbert.testing_samples ?? "-"}</p>
                    <p className="subtle-note">{distilbert.note || "Preliminary evaluation."}</p>
                  </div>
                </div>
                <div className="report-card">
                  <div className="report-info">
                    <h3>Custom PyTorch Neural Network</h3>
                    <p>Accuracy: {percent(pytorch.accuracy)}</p>
                    <p>Weighted F1: {percent(pytorch.weighted_f1)}</p>
                    <p>Training samples: {pytorch.training_samples ?? "-"}</p>
                    <p>Testing samples: {pytorch.testing_samples ?? "-"}</p>
                    <p className="subtle-note">Very small evaluation dataset. Results are not reliable for production comparison.</p>
                  </div>
                </div>
              </div>
            </div>

            <div className="content-card">
              <div className="card-heading">
                <div>
                  <h3>Text intelligence</h3>
                  <p>Word2Vec vocabulary and word similarity results.</p>
                </div>
              </div>
              <p>Algorithm: {word2vec.algorithm || "Word2Vec"}</p>
              <p>Vector size: {word2vec.vector_size ?? "-"}</p>
              <p>Vocabulary size: {word2vec.vocabulary_size ?? "-"}</p>
              <h4>Words similar to laptop</h4>
              <div className="report-grid">
                {(word2vec.similar_words_to_laptop || []).map(item => (
                  <div className="report-card" key={item.word}>
                    <div className="report-info">
                      <h3>{item.word}</h3>
                      <p>Similarity: {Number(item.similarity).toFixed(3)}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="content-card">
              <div className="card-heading">
                <div>
                  <h3>Entity extraction</h3>
                  <p>Actual entity extraction results from the ticket report.</p>
                </div>
              </div>
              <div className="stats-grid">
                <StatCard label="Tickets analysed" value={entities.length} detail="Ticket entity records" />
                <StatCard label="Tickets with entities" value={extractedCount} detail="Non-empty extracted entities" tone="green" />
                <StatCard label="Tickets without entities" value={entities.length - extractedCount} detail="No entities detected" tone="orange" />
              </div>
            </div>

            <div className="content-card">
              <div className="card-heading">
                <div>
                  <h3>Detailed model reports</h3>
                  <p>Raw evaluation reports returned by the backend.</p>
                </div>
              </div>
              <ReportPanel
                reports={Object.fromEntries(
                  Object.entries(reports).filter(([key]) =>
                    /ticket|distilbert|entity|word2vec|pytorch/i.test(key)
                  )
                )}
              />
            </div>
          </>
        );
      }
      case "Analytics Reports":
        return (
          <>
            <SectionTitle
              eyebrow="ANALYTICS CENTRE"
              title="Analytics & reports"
              description="Explore exploratory data analysis charts and machine learning visualizations."
            />

            <div className="content-card chart-section">
              <div className="card-heading">
                <div>
                  <h3>Exploratory data analysis</h3>
                  <p>Customer, revenue and behavioral patterns.</p>
                </div>

                <span className="count-label">
                  {edaCharts.length || "-"} charts
                </span>
              </div>

              <div className="charts-grid">
                {(edaCharts.length
                  ? edaCharts
                  : allCharts.filter(chart =>
                      String(chart.category || "").toLowerCase().includes("eda")
                    )
                ).map((chart, index) => (
                  <ChartCard
                    chart={chart}
                    key={`${chart.title}-${index}`}
                  />
                ))}
              </div>

              {!edaCharts.length && (
                <p className="subtle-note">
                  EDA category metadata was not supplied by the API.
                  Check the chart list returned by /dashboard.
                </p>
              )}
            </div>

            <div className="content-card chart-section">
              <div className="card-heading">
                <div>
                  <h3>Machine learning visualizations</h3>
                  <p>Model comparisons and customer segmentation outputs.</p>
                </div>

                <span className="count-label">
                  {mlCharts.length || "-"} charts
                </span>
              </div>

              <div className="charts-grid">
                {(mlCharts.length
                  ? mlCharts
                  : allCharts.filter(chart =>
                      String(chart.category || "").toLowerCase().includes("machine")
                    )
                ).map((chart, index) => (
                  <ChartCard
                    chart={chart}
                    key={`${chart.title}-${index}`}
                  />
                ))}
              </div>

              {!mlCharts.length && (
                <p className="subtle-note">
                  Machine learning category metadata was not supplied by the API.
                  Check the chart list returned by /dashboard.
                </p>
              )}
            </div>

            <div className="content-card">
              <div className="card-heading">
                <div>
                  <h3>Model reports</h3>
                  <p>Structured JSON reports from the backend.</p>
                </div>
              </div>

              <ReportPanel reports={reports} />
            </div>
          </>
        );

      case "RAG Chat":
        return (
          <>
            <SectionTitle
              eyebrow="KNOWLEDGE ASSISTANT"
              title="RAG Chat"
              description="Ask questions using your enterprise knowledge base and retrieved documents."
            />

            <div className="rag-layout">
              <div className="rag-chat-panel">
                <div className="rag-chat-header">
                  <div className="rag-avatar"></div>

                  <div>
                    <strong>NexaOps Knowledge Assistant</strong>
                    <span><i /> Chat interface</span>
                  </div>
                </div>

                                <div className="rag-welcome">
                  <div className="rag-big-icon">âœ§</div>
                  <h3>Ask your enterprise knowledge base</h3>
                  <p>Ask questions about your uploaded enterprise documents.</p>
                </div>

                <div className="rag-messages">
                  {ragMessages.map((message, index) => (
                    <div className={`rag-message ${message.role}`} key={index}>
                      <strong>{message.role === "user" ? "You" : "NexaOps AI"}</strong>
                      <p>{message.content}</p>
                      {message.sources?.length > 0 && (
                        <div className="rag-message-sources">
                          <strong>Sources</strong>
                          {message.sources.map((source, sourceIndex) => (
                            <div key={sourceIndex}>
                              {source.document} - Page {(Number(source.page) || 1)}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                  {ragLoading && (
                    <div className="rag-message assistant">
                      <strong>NexaOps AI</strong>
                      <p>Searching uploaded documents...</p>
                    </div>
                  )}
                </div>

                {ragError && (
                  <div className="connection-notice">
                    <strong>Request failed</strong>
                    <span>{ragError}</span>
                  </div>
                )}
                <div className="rag-input-row">
                  <input
                    value={ragQuestion}
                    onChange={event => setRagQuestion(event.target.value)}
                    onKeyDown={event => {
                      if (event.key === "Enter" && !event.shiftKey) {
                        event.preventDefault();
                        sendRagMessage();
                      }
                    }}
                    disabled={ragLoading}
                    placeholder="Ask about your uploaded documents..."
                  />
                  <button
                    onClick={sendRagMessage}
                    disabled={ragLoading || !ragQuestion.trim()}
                  >
                    {ragLoading ? "..." : "Send â†‘"}
                  </button>
                </div>
              </div>

              <div className="rag-side-panel">
                <h3>Answer sources</h3>
                <p>
                  Retrieved document chunks and citations will appear here
                  after the RAG endpoint is connected.
                </p>

                <div className="source-placeholder">
                  {ragMessages.slice().reverse().find(message => message.role === "assistant" && message.sources?.length)?.sources.map((source, index) => (
                    <div key={index}>
                      {source.document} - Page {(Number(source.page) || 1)}
                    </div>
                  )) || <span>No sources retrieved</span>}
                </div>

                <div className="source-placeholder">
                  {ragMessages.filter(message => message.role === "user").length > 0
                    ? `${ragMessages.filter(message => message.role === "user").length} questions asked`
                    : <span>No conversation history</span>}
                </div>
              </div>
            </div>
          </>
        );

      case "Document Analyzer":
        return <DocumentAnalyzer onUploadComplete={() => setDashboardRefresh(value => value + 1)} />;

      case "Knowledge Base":
        return <KnowledgeBase />;

      case "AI Operations Agent":
        return <Agent />;

      case "Approvals & Audit":
        return <ApprovalsAudit />;

      default:
        return null;
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            N<span></span>
          </div>

          <div className="brand-name">
            NexaOps<span>AI PLATFORM</span>
          </div>
        </div>

        <div className="workspace-switch">
          

          <div>
            <strong>Enterprise Workspace</strong>
            <small>Business operations</small>
          </div>

          <span className="switch-arrow"></span>
        </div>

        <nav className="sidebar-nav">
          {menuGroups.map(group => (
            <div className="nav-group" key={group.label}>
              <div className="nav-label">{group.label}</div>

              {group.items.map(item => (
                <button
                  key={item.name}
                  className={`nav-item ${activePage === item.name ? "active" : ""}`}
                  onClick={() => navigate(item.name)}
                >
                  <span className="nav-icon">{(() => { const Icon = sidebarIcons[item.icon]; return Icon ? <Icon size={18} strokeWidth={1.8} /> : null; })()}</span>
                  <span>{item.name}</span>

                  {activePage === item.name && (
                    <span className="active-indicator" />
                  )}
                </button>
              ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="help-card">
            <span>?</span>

            <div>
              <strong>Need assistance?</strong>
              <small>Explore platform support</small>
            </div>
          </div>

          <div className="profile-row">
            

            <div>
              <strong>Workspace Admin</strong>
              <small>Administrator</small>
            </div>

            
          </div>
        </div>
      </aside>

      <main className="main-area">

        {activePage !== "Enterprise Home" && (
          <header className="topbar">
            <div className="breadcrumb">
              <span>Workspace</span>
              <b>/</b>
              <strong>{activePage}</strong>
            </div>

            <div className="topbar-actions">
              <div className={`api-status ${error ? "offline" : ""}`}>
                <span />
                
              </div>

              
            </div>
          </header>
        )}

        <div className="page-content">
          {error && (
            <div className="error-banner">
              <strong>Backend connection issue</strong>

              <span>
                {error}. Make sure FastAPI is running at localhost:8000.
              </span>

              <button onClick={() => window.location.reload()}>
                Retry
              </button>
            </div>
          )}

          {renderPage()}

          <footer className="page-footer">
            <span>Copyright 2026 NexaOps AI</span>
            <span>
              Enterprise Customer Intelligence & Operations Platform
            </span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;

















