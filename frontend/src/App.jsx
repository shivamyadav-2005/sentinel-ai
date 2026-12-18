import { useEffect, useState } from "react";
import "./App.css";
import "./History.css";
import FindingLifecycle from "./components/FindingLifecycle";
import InvestigationWorkspace from "./components/InvestigationWorkspace";
import ResponseWorkspace from "./components/ResponseWorkspace";
<a className="nav-link" href="#response">
  <span>⚡</span> Response Workspace
</a>

const API_URL = "http://127.0.0.1:8000";

const detailPanelStyle = {
  marginTop: "12px",
  padding: "14px",
  border: "1px solid var(--border-color, #2d3748)",
  borderRadius: "10px",
  background: "var(--panel-background, #111827)",
  lineHeight: 1.6,
};

const analystPanelStyle = {
  display: "flex",
  flexDirection: "column",
  gap: "16px",
};

const chatMessagesStyle = {
  display: "flex",
  flexDirection: "column",
  gap: "12px",
  maxHeight: "450px",
  overflowY: "auto",
  padding: "12px 0",
};

const suggestedQuestions = [
  "Which security issue should I fix first?",
  "Explain my highest-risk finding.",
  "How can I fix this issue?",
  "Summarize my latest scan.",
];

const riskBadgeStyles = {
  HIGH: {
    background: "#3a202b",
    border: "1px solid #713b4b",
    color: "#ff9cab",
  },
  MEDIUM: {
    background: "#332b1b",
    border: "1px solid #6b572e",
    color: "#f1d087",
  },
  LOW: {
    background: "#1b3028",
    border: "1px solid #2d5a49",
    color: "#7ce0b7",
  },
  INFO: {
    background: "#1c2a3e",
    border: "1px solid #34465f",
    color: "#9bc7ff",
  },
};

function RiskBadge({ level }) {
  const style = riskBadgeStyles[level] ?? riskBadgeStyles.INFO;

  return (
    <span
      style={{
        ...style,
        display: "inline-block",
        padding: "5px 8px",
        borderRadius: "5px",
        fontSize: "8px",
        fontWeight: 700,
        letterSpacing: "0.4px",
      }}
    >
      {level ?? "INFO"}
    </span>
  );
}

function App() {
  const [region, setRegion] = useState("ap-south-1");
  const [scanName, setScanName] = useState("SentinelAI Security Audit");
  const [scan, setScan] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [olderScanId, setOlderScanId] = useState("");
  const [newerScanId, setNewerScanId] = useState("");
  const [comparison, setComparison] = useState(null);
  const [comparisonLoading, setComparisonLoading] = useState(false);
  const [comparisonError, setComparisonError] = useState("");

  const [analystQuestion, setAnalystQuestion] = useState("");
  const [analystMessages, setAnalystMessages] = useState([]);
  const [analystLoading, setAnalystLoading] = useState(false);
  const [analystError, setAnalystError] = useState("");

  async function loadHistory() {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const response = await fetch(`${API_URL}/scans/history/`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load scan history.");
      }

      const scans = data.scans ?? [];
      setHistory(scans);
      setOlderScanId((current) => {
        if (current && scans.some((item) => String(item.id) === current)) return current;
        return scans.length > 1 ? String(scans[1].id) : "";
      });
      setNewerScanId((current) => {
        if (current && scans.some((item) => String(item.id) === current)) return current;
        return scans.length > 0 ? String(scans[0].id) : "";
      });
    } catch (err) {
      setHistoryError(
        err instanceof TypeError
          ? "Cannot connect to the API. Make sure the backend is running."
          : err.message,
      );
    } finally {
      setHistoryLoading(false);
    }
  }

  useEffect(() => {
    loadHistory();
  }, []);

  async function compareSelectedScans() {
    if (!olderScanId || !newerScanId) return;

    setComparisonLoading(true);
    setComparisonError("");
    setComparison(null);

    try {
      const params = new URLSearchParams({
        older_scan_id: olderScanId,
        newer_scan_id: newerScanId,
      });
      const response = await fetch(`${API_URL}/scans/history/compare?${params}`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to compare selected scans.");
      }

      setComparison(data);
    } catch (err) {
      setComparisonError(
        err instanceof TypeError
          ? "Cannot connect to the comparison API. Check that the backend is running."
          : err.message,
      );
    } finally {
      setComparisonLoading(false);
    }
  }

  function formatDate(value) {
    if (!value) return "Date unavailable";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
  }

  async function runScan(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setScan(null);
    setAnalystMessages([]);
    setAnalystError("");

    try {
      const response = await fetch(`${API_URL}/scans/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          region: region.trim(),
          scan_name: scanName.trim(),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        const detail = Array.isArray(data.detail)
          ? data.detail.map((item) => item.msg).join(", ")
          : data.detail || data.error?.message || "The scan request failed.";

        throw new Error(detail);
      }

      setScan(data);
      await loadHistory();
    } catch (err) {
      setError(
        err instanceof TypeError
          ? "Cannot connect to the API. Make sure the SentinelAI backend is running."
          : err.message,
      );
    } finally {
      setLoading(false);
    }
  }

  const findings = scan?.findings ?? [];

  const riskCounts = {
    HIGH: findings.filter((finding) => finding.risk_level === "HIGH").length,
    MEDIUM: findings.filter((finding) => finding.risk_level === "MEDIUM").length,
    LOW: findings.filter((finding) => finding.risk_level === "LOW").length,
    INFO: findings.filter((finding) => finding.risk_level === "INFO").length,
  };

  const warningCount = findings.filter(
    (finding) => finding.status === "WARNING",
  ).length;

  const passedCount = findings.filter(
    (finding) => finding.status === "PASS",
  ).length;

  const highSeverityCount = findings.filter(
    (finding) => finding.severity === "HIGH",
  ).length;

  function downloadReport() {
    if (!scan) return;

    const report = {
      generated_at: new Date().toISOString(),
      ...scan,
    };

    const blob = new Blob([JSON.stringify(report, null, 2)], {
      type: "application/json",
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "sentinelai-scan-report.json";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  async function sendAnalystMessage(question) {
    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || analystLoading) return;

    if (!scan || findings.length === 0) {
      setAnalystError("Run a security scan before asking the analyst.");
      return;
    }

    setAnalystError("");
    setAnalystQuestion("");

    setAnalystMessages((previous) => [
      ...previous,
      {
        role: "user",
        content: trimmedQuestion,
      },
    ]);

    setAnalystLoading(true);

    try {
      const response = await fetch(`${API_URL}/analyst/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          question: trimmedQuestion,
          findings,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        const detail = Array.isArray(data.detail)
          ? data.detail.map((item) => item.msg).join(", ")
          : data.detail || data.error?.message || "Analyst request failed.";

        throw new Error(detail);
      }

      setAnalystMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: data.answer,
          priority: data.priority,
          source: data.source,
          riskScore: data.risk_score,
          riskLevel: data.risk_level,
          riskExplanation: data.risk_explanation,
        },
      ]);
    } catch (err) {
      setAnalystError(
        err instanceof TypeError
          ? "Cannot connect to the Analyst API. Check that the backend is running."
          : err.message,
      );
    } finally {
      setAnalystLoading(false);
    }
  }

  function handleAnalystSubmit(event) {
    event.preventDefault();
    sendAnalystMessage(analystQuestion);
  }

  const statCards = [
    {
      label: "HIGH RISK",
      count: riskCounts.HIGH,
      description: "Requires immediate review",
      icon: "!",
      color: "red",
    },
    {
      label: "MEDIUM RISK",
      count: riskCounts.MEDIUM,
      description: "Requires attention",
      icon: "!",
      color: "amber",
    },
    {
      label: "LOW RISK",
      count: riskCounts.LOW,
      description: "Lower-priority findings",
      icon: "↓",
      color: "green",
    },
    {
      label: "INFO",
      count: riskCounts.INFO,
      description: "Informational findings",
      icon: "i",
      color: "purple",
    },
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#overview" aria-label="SentinelAI home">
          <span className="brand-mark">S</span>
          <span>
            <strong>SentinelAI</strong>
            <small>Cloud Security Platform</small>
          </span>
        </a>

        <div className="sidebar-label">WORKSPACE</div>

        <nav className="navigation">
          <a className="nav-link active" href="#overview">
            <span>▦</span> Overview
          </a>
          <a className="nav-link" href="#scanner">
            <span>⌕</span> Security Scanner
          </a>
          <a className="nav-link" href="#findings">
            <span>◈</span> Findings
          </a>
          <a className="nav-link" href="#lifecycle">
            <span>◎</span> Finding Lifecycle
          </a>
          <a className="nav-link" href="#investigations">
           <span>⌕</span> Investigations
          </a>
          <a className="nav-link" href="#history">
            <span>↻</span> Scan History
          </a>
          <a className="nav-link" href="#analyst">
            <span>✧</span> Analyst Mode
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="connection-indicator">
            <span className="status-dot" />
            <div>
              <strong>Local environment</strong>
              <small>Mock data mode</small>
            </div>
          </div>
          <p>SentinelAI · Development</p>
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> <strong>Overview</strong>
          </div>
          <div className="environment-pill">
            <span className="status-dot" /> DEVELOPMENT
          </div>
        </header>

        <section className="page-heading">
          <div>
            <p className="eyebrow">CLOUD SECURITY INTELLIGENCE</p>
            <h1>Security overview</h1>
            <p className="page-description">
              Scan cloud configurations and review security findings in one
              place.
            </p>
          </div>

          <div className="scan-mode">
            <span className="mode-icon">◇</span>
            <span>
              <strong>Demo environment</strong>
              <small>No live AWS connection</small>
            </span>
          </div>
        </section>

        <section className="stats-grid" aria-label="Risk overview">
          {statCards.map((card) => (
            <article className="stat-card" key={card.label}>
              <div className="stat-top">
                <span>{card.label}</span>
                <span className={`stat-icon ${card.color}`}>{card.icon}</span>
              </div>

              <strong className="stat-value">
                {scan ? card.count : "â€”"}
              </strong>

              <p className="muted">
                {scan ? card.description : "Run a scan to begin"}
              </p>
            </article>
          ))}
        </section>

        <section className="content-grid">
          <article className="panel scan-panel" id="scanner">
            <div className="panel-heading">
              <div>
                <h2>Run a security scan</h2>
                <p>Configure a scan using the local demo dataset.</p>
              </div>
              <span className="panel-symbol">⌘</span>
            </div>

            <form className="scan-form" onSubmit={runScan}>
              <label htmlFor="scan-name">Scan name</label>
              <input
                id="scan-name"
                value={scanName}
                onChange={(event) => setScanName(event.target.value)}
                maxLength={100}
                required
                placeholder="e.g. Production security audit"
              />

              <label htmlFor="region">Cloud region</label>
              <select
                id="region"
                value={region}
                onChange={(event) => setRegion(event.target.value)}
                required
              >
                <option value="ap-south-1">Asia Pacific · Mumbai</option>
                <option value="us-east-1">US East · N. Virginia</option>
                <option value="us-west-2">US West · Oregon</option>
                <option value="eu-west-1">Europe · Ireland</option>
              </select>

              <div className="form-note">
                <span>ⓘ</span>
                This scan uses sample S3 configuration data. The selected
                region is recorded but no AWS resources are contacted.
              </div>

              <button
                className="primary-button"
                type="submit"
                disabled={loading}
              >
                {loading ? (
                  <>
                    <span className="spinner" /> Scanning...
                  </>
                ) : (
                  <>
                    Run security scan <span>→</span>
                  </>
                )}
              </button>
            </form>

            {error && (
              <div className="error-message" role="alert">
                <strong>Scan failed</strong>
                <p>{error}</p>
              </div>
            )}
          </article>

          <article className="panel status-panel">
            <div className="panel-heading">
              <div>
                <h2>Scanner status</h2>
                <p>Current application connectivity.</p>
              </div>
              <span className="status-dot large" />
            </div>

            <div className="service-row">
              <span className="service-icon">API</span>
              <span className="service-copy">
                <strong>SentinelAI API</strong>
                <small>FastAPI · localhost:8000</small>
              </span>
              <span className="service-badge">Local</span>
            </div>

            <div className="service-row">
              <span className="service-icon">S3</span>
              <span className="service-copy">
                <strong>S3 analysis engine</strong>
                <small>Local security rules</small>
              </span>
              <span className="service-badge">Available</span>
            </div>

            <div className="service-row">
              <span className="service-icon">AI</span>
              <span className="service-copy">
                <strong>Analyst engine</strong>
                <small>Local rule-based analysis</small>
              </span>
              <span className="service-badge">Available</span>
            </div>

            <div className="notice-box">
              <span>ⓘ</span>
              <p>
                Analyst responses use local rules and supplied mock scan
                findings. AWS and external AI integrations are not active.
              </p>
            </div>
          </article>
        </section>

        <section className="panel findings-panel" id="findings">
          <div className="panel-heading findings-heading">
            <div>
              <h2>Security findings</h2>
              <p>
                {scan
                  ? `Results for ${scan.scan.scan_name}`
                  : "Run a scan to populate the findings table."}
              </p>
            </div>

            <button
              className="secondary-button"
              type="button"
              onClick={downloadReport}
              disabled={!scan}
            >
              ↓ Export JSON
            </button>
          </div>

          {!scan && !loading && (
            <div className="empty-state">
              <div className="empty-icon">⌕</div>
              <strong>No scan results yet</strong>
              <p>Run a security scan to see findings here.</p>
            </div>
          )}

          {loading && (
            <div className="empty-state">
              <span className="spinner dark-spinner" />
              <strong>Analyzing mock security configuration...</strong>
            </div>
          )}

          {scan && (
            <>
              <div className="scan-meta">
                <span>
                  <span className="status-dot" /> Completed
                </span>
                <span>Region: {scan.scan.region}</span>
                <span>Source: {scan.source}</span>
                <span>Priority: Highest risk first</span>
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>SECURITY CHECK</th>
                      <th>STATUS</th>
                      <th>SEVERITY</th>
                      <th>RISK SCORE</th>
                      <th>RISK LEVEL</th>
                      <th>MESSAGE &amp; GUIDANCE</th>
                    </tr>
                  </thead>

                  <tbody>
                    {findings.map((finding, index) => (
                      <tr key={`${finding.check}-${index}`}>
                        <td>
                          <strong>
                            {finding.check.replaceAll("_", " ")}
                          </strong>
                          <small>{finding.bucket_name}</small>
                        </td>

                        <td>
                          <span
                            className={`result-badge ${
                              finding.status === "PASS" ? "pass" : "warning"
                            }`}
                          >
                            {finding.status}
                          </span>
                        </td>

                        <td>
                          <span
                            className={`severity-badge ${finding.severity.toLowerCase()}`}
                          >
                            {finding.severity}
                          </span>
                        </td>

                        <td>
                          <strong>
                            {finding.risk_score ?? "â€”"}/100
                          </strong>
                          <small>Prototype score</small>
                        </td>

                        <td>
                          <RiskBadge level={finding.risk_level} />
                        </td>

                        <td className="message-cell">
                          <p>{finding.message}</p>

                          <details style={{ marginTop: "10px" }}>
                            <summary
                              style={{
                                cursor: "pointer",
                                fontWeight: 600,
                                padding: "6px 0",
                              }}
                            >
                              View explanation &amp; remediation
                            </summary>

                            <div style={detailPanelStyle}>
                              <h4>Explanation</h4>
                              <p>{finding.explanation}</p>

                              <h4 style={{ marginTop: "14px" }}>
                                Potential impact
                              </h4>
                              <p>{finding.potential_impact}</p>

                              <h4 style={{ marginTop: "14px" }}>
                                Risk calculation
                              </h4>
                              <p>{finding.risk_explanation}</p>

                              <h4 style={{ marginTop: "14px" }}>
                                Recommended remediation
                              </h4>

                              <ol style={{ paddingLeft: "22px" }}>
                                {(finding.remediation ?? []).map(
                                  (step, stepIndex) => (
                                    <li
                                      key={stepIndex}
                                      style={{ marginBottom: "7px" }}
                                    >
                                      {step}
                                    </li>
                                  ),
                                )}
                              </ol>

                              <p
                                style={{
                                  marginTop: "12px",
                                  fontSize: "0.85em",
                                  opacity: 0.8,
                                }}
                              >
                                Guidance is rule-based and based on mock data.
                                Verify the actual AWS configuration before
                                making changes.
                              </p>
                            </div>
                          </details>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <p className="results-disclaimer">
                These are mock-data results for development. They do not
                confirm the security posture of any real AWS account. Risk
                scores are prototype heuristics, not probabilities or
                validated industry risk ratings.
              </p>
            </>
          )}
        </section>

        <FindingLifecycle />
        <InvestigationWorkspace />
        <ResponseWorkspace />
        <section className="panel history-panel" id="history">
          <div className="panel-heading history-heading">
            <div>
              <p className="eyebrow">PERSISTENT SCAN RECORDS</p>
              <h2>Scan history &amp; comparison</h2>
              <p>Review saved scan snapshots and identify security posture changes.</p>
            </div>
            <button
              className="secondary-button"
              type="button"
              onClick={loadHistory}
              disabled={historyLoading}
            >
              {historyLoading ? "Refreshing..." : "↻ Refresh history"}
            </button>
          </div>

          {historyError && (
            <div className="error-message history-error" role="alert">
              <strong>History unavailable</strong>
              <p>{historyError}</p>
            </div>
          )}

          <div className="history-content">
            <div className="history-list-heading">
              <div>
                <strong>Saved scans</strong>
                <small>{history.length} scan{history.length === 1 ? "" : "s"} stored locally</small>
              </div>
              <span className="service-badge">SQLite · Local</span>
            </div>

            {historyLoading && history.length === 0 ? (
              <div className="history-empty">Loading saved scans...</div>
            ) : history.length === 0 ? (
              <div className="history-empty">
                <strong>No saved scans yet</strong>
                <p>Run a security scan to create your first historical snapshot.</p>
              </div>
            ) : (
              <div className="history-list">
                {history.map((item) => (
                  <article className="history-item" key={item.id}>
                    <div className="history-item-main">
                      <span className="history-id">SCAN #{item.id}</span>
                      <strong>{item.scan_name}</strong>
                      <small>{formatDate(item.created_at)}</small>
                    </div>
                    <div className="history-item-meta">
                      <span>{item.region}</span>
                      <span>{item.finding_count} findings</span>
                      <span className="history-source">{item.source}</span>
                    </div>
                  </article>
                ))}
              </div>
            )}

            <div className="comparison-divider" />

            <div className="history-list-heading comparison-title">
              <div>
                <strong>Compare two scans</strong>
                <small>Choose an older and a newer snapshot from the same region and source.</small>
              </div>
            </div>

            <div className="comparison-controls">
              <label>
                Older scan
                <select
                  value={olderScanId}
                  onChange={(event) => {
                    setOlderScanId(event.target.value);
                    setComparison(null);
                    setComparisonError("");
                  }}
                  disabled={history.length < 2 || comparisonLoading}
                >
                  <option value="">Select older scan</option>
                  {history.map((item) => (
                    <option key={item.id} value={item.id}>
                      #{item.id} · {item.scan_name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Newer scan
                <select
                  value={newerScanId}
                  onChange={(event) => {
                    setNewerScanId(event.target.value);
                    setComparison(null);
                    setComparisonError("");
                  }}
                  disabled={history.length < 2 || comparisonLoading}
                >
                  <option value="">Select newer scan</option>
                  {history.map((item) => (
                    <option key={item.id} value={item.id}>
                      #{item.id} · {item.scan_name}
                    </option>
                  ))}
                </select>
              </label>
              <button
                className="primary-button comparison-button"
                type="button"
                onClick={compareSelectedScans}
                disabled={history.length < 2 || !olderScanId || !newerScanId || olderScanId === newerScanId || comparisonLoading}
              >
                {comparisonLoading ? "Comparing..." : "Compare scans →"}
              </button>
            </div>

            {history.length < 2 && (
              <p className="comparison-hint">At least two saved scans are required for comparison.</p>
            )}
            {comparisonError && (
              <div className="error-message" role="alert">
                <strong>Comparison failed</strong>
                <p>{comparisonError}</p>
              </div>
            )}

            {comparison && (
              <div className="comparison-results">
                <div className="comparison-result-heading">
                  <div>
                    <strong>{comparison.older_scan.scan_name}</strong>
                    <small>Compared with {comparison.newer_scan.scan_name}</small>
                  </div>
                  <span className={`trend-badge ${comparison.aggregate_risk.trend}`}>
                    Risk {comparison.aggregate_risk.trend}
                  </span>
                </div>

                <div className="comparison-stats">
                  <div className="comparison-stat new-stat">
                    <span>NEW FINDINGS</span>
                    <strong>{comparison.summary.new_findings}</strong>
                  </div>
                  <div className="comparison-stat resolved-stat">
                    <span>RESOLVED</span>
                    <strong>{comparison.summary.resolved_findings}</strong>
                  </div>
                  <div className="comparison-stat unchanged-stat">
                    <span>UNCHANGED</span>
                    <strong>{comparison.summary.unchanged_findings}</strong>
                  </div>
                  <div className="comparison-stat changed-stat">
                    <span>RISK CHANGES</span>
                    <strong>{comparison.summary.risk_changes}</strong>
                  </div>
                </div>

                <div className="aggregate-risk-row">
                  <div>
                    <small>OLDER AGGREGATE SCORE</small>
                    <strong>{comparison.aggregate_risk.older_total_score}</strong>
                  </div>
                  <span className="aggregate-arrow">→</span>
                  <div>
                    <small>NEWER AGGREGATE SCORE</small>
                    <strong>{comparison.aggregate_risk.newer_total_score}</strong>
                  </div>
                  <div className="aggregate-delta">
                    <small>SCORE DELTA</small>
                    <strong>{comparison.aggregate_risk.score_delta > 0 ? "+" : ""}{comparison.aggregate_risk.score_delta}</strong>
                  </div>
                </div>

                <div className="comparison-detail-grid">
                  <section className="comparison-detail-section">
                    <h3>
                      New findings
                      <span className="comparison-detail-count">{comparison.new_findings.length}</span>
                    </h3>
                    {comparison.new_findings.length === 0 ? (
                      <p className="comparison-detail-empty">No new findings were introduced in the newer scan.</p>
                    ) : (
                      comparison.new_findings.map((finding, index) => (
                        <article className="comparison-finding-card" key={`new-${finding.bucket_name}-${finding.check}-${index}`}>
                          <div className="comparison-finding-top">
                            <div className="comparison-finding-title">{finding.check.replaceAll("_", " ")}</div>
                            <RiskBadge level={finding.risk_level} />
                          </div>
                          <div className="comparison-finding-bucket">{finding.bucket_name}</div>
                          <p className="comparison-finding-message">{finding.message}</p>
                          <div className="comparison-finding-meta">
                            <span>Status: {finding.status}</span>
                            <span>Risk score: {finding.risk_score ?? "N/A"}</span>
                          </div>
                        </article>
                      ))
                    )}
                  </section>

                  <section className="comparison-detail-section">
                    <h3>
                      Resolved findings
                      <span className="comparison-detail-count">{comparison.resolved_findings.length}</span>
                    </h3>
                    {comparison.resolved_findings.length === 0 ? (
                      <p className="comparison-detail-empty">No previous findings were absent from the newer scan.</p>
                    ) : (
                      comparison.resolved_findings.map((finding, index) => (
                        <article className="comparison-finding-card" key={`resolved-${finding.bucket_name}-${finding.check}-${index}`}>
                          <div className="comparison-finding-top">
                            <div className="comparison-finding-title">{finding.check.replaceAll("_", " ")}</div>
                            <RiskBadge level={finding.risk_level} />
                          </div>
                          <div className="comparison-finding-bucket">{finding.bucket_name}</div>
                          <p className="comparison-finding-message">{finding.message}</p>
                          <div className="comparison-finding-meta">
                            <span>Previous status: {finding.status}</span>
                            <span>Previous risk score: {finding.risk_score ?? "N/A"}</span>
                          </div>
                        </article>
                      ))
                    )}
                  </section>

                  <section className="comparison-detail-section">
                    <h3>
                      Unchanged findings
                      <span className="comparison-detail-count">{comparison.unchanged_findings.length}</span>
                    </h3>
                    {comparison.unchanged_findings.length === 0 ? (
                      <p className="comparison-detail-empty">No findings remained unchanged between these scans.</p>
                    ) : (
                      comparison.unchanged_findings.map((item, index) => (
                        <article className="comparison-finding-card" key={`unchanged-${item.identity.bucket_name}-${item.identity.check}-${index}`}>
                          <div className="comparison-finding-top">
                            <div className="comparison-finding-title">{item.identity.check.replaceAll("_", " ")}</div>
                            <RiskBadge level={item.finding.risk_level} />
                          </div>
                          <div className="comparison-finding-bucket">{item.identity.bucket_name}</div>
                          <p className="comparison-finding-message">{item.finding.message}</p>
                          <div className="comparison-finding-meta">
                            <span>Older score: {item.older_risk_score}</span>
                            <span>Newer score: {item.newer_risk_score}</span>
                            <span className="comparison-risk-delta">Delta: {item.risk_score_delta > 0 ? "+" : ""}{item.risk_score_delta}</span>
                          </div>
                        </article>
                      ))
                    )}
                  </section>

                  <section className="comparison-detail-section">
                    <h3>
                      Finding-level risk changes
                      <span className="comparison-detail-count">{comparison.risk_changes.length}</span>
                    </h3>
                    {comparison.risk_changes.length === 0 ? (
                      <p className="comparison-detail-empty">No individual finding risk scores changed between these scans.</p>
                    ) : (
                      comparison.risk_changes.map((item, index) => (
                        <article className="comparison-finding-card" key={`risk-${item.bucket_name}-${item.check}-${index}`}>
                          <div className="comparison-finding-title">{item.check.replaceAll("_", " ")}</div>
                          <div className="comparison-finding-bucket">{item.bucket_name}</div>
                          <div className="comparison-finding-meta">
                            <span>Older score: {item.older_risk_score}</span>
                            <span>Newer score: {item.newer_risk_score}</span>
                            <span className="comparison-risk-delta">Delta: {item.risk_score_delta > 0 ? "+" : ""}{item.risk_score_delta}</span>
                          </div>
                        </article>
                      ))
                    )}
                  </section>
                </div>

                <p className="comparison-disclaimer">
                  Aggregate risk is the sum of finding scores and is not normalized to 0–100. Finding identity is matched by bucket name and check. These comparisons use the stored scan data and do not represent a live AWS assessment.
                </p>
              </div>
            )}
          </div>
        </section>

        <section className="panel" id="analyst" style={{ marginTop: "24px" }}>
          <div className="panel-heading">
            <div>
              <p className="eyebrow">SENTINELAI INTELLIGENCE</p>
              <h2>Security Analyst</h2>
              <p>
                Ask questions about findings from your latest security scan.
              </p>
            </div>
            <span className="service-badge">Rule-based</span>
          </div>

          <div style={analystPanelStyle}>
            <div
              style={{
                padding: "12px 14px",
                borderRadius: "10px",
                background: "var(--panel-background, #111827)",
                border: "1px solid var(--border-color, #2d3748)",
                fontSize: "0.9rem",
                lineHeight: 1.6,
              }}
            >
              <strong>Analysis mode: Local rule-based engine</strong>
              <p style={{ marginTop: "5px" }}>
                This analyst uses the findings supplied from your latest
                mock-data scan. It does not use an external AI model or connect
                to AWS.
              </p>
            </div>

            {!scan && (
              <div className="empty-state">
                <strong>Scan required</strong>
                <p>
                  Run a security scan first. The analyst will then be able to
                  answer questions about its findings.
                </p>
              </div>
            )}

            {scan && (
              <>
                <div style={chatMessagesStyle} aria-live="polite">
                  {analystMessages.length === 0 && (
                    <div
                      style={{
                        alignSelf: "flex-start",
                        maxWidth: "85%",
                        padding: "14px",
                        borderRadius: "12px",
                        background: "var(--panel-background, #111827)",
                        border: "1px solid var(--border-color, #2d3748)",
                        lineHeight: 1.6,
                      }}
                    >
                      <strong>SentinelAI Analyst</strong>
                      <p style={{ marginTop: "6px" }}>
                        Your latest scan has {findings.length} findings,
                        including {highSeverityCount} HIGH severity findings.
                        What would you like to understand?
                      </p>
                    </div>
                  )}

                  {analystMessages.map((message, index) => (
                    <div
                      key={`${message.role}-${index}`}
                      style={{
                        alignSelf:
                          message.role === "user" ? "flex-end" : "flex-start",
                        maxWidth: "85%",
                        padding: "14px",
                        borderRadius: "12px",
                        background:
                          message.role === "user"
                            ? "var(--accent-color, #4338ca)"
                            : "var(--panel-background, #111827)",
                        color: message.role === "user" ? "#ffffff" : "inherit",
                        border:
                          message.role === "assistant"
                            ? "1px solid var(--border-color, #2d3748)"
                            : "none",
                        lineHeight: 1.6,
                        whiteSpace: "pre-wrap",
                      }}
                    >
                      <strong>
                        {message.role === "user"
                          ? "You"
                          : "SentinelAI Analyst"}
                      </strong>

                      <p style={{ marginTop: "6px" }}>{message.content}</p>

                      {message.role === "assistant" && (
                        <div
                          style={{
                            marginTop: "10px",
                            fontSize: "0.78rem",
                            opacity: 0.75,
                          }}
                        >
                          Priority: {message.priority} · Source: {message.source}
                        </div>
                      )}

                      {message.role === "assistant" &&
                        message.riskScore !== null &&
                        message.riskScore !== undefined && (
                          <div
                            style={{
                              marginTop: "14px",
                              padding: "13px",
                              borderRadius: "9px",
                              border: "1px solid #343b50",
                              background: "#0d111b",
                            }}
                          >
                            <div
                              style={{
                                display: "flex",
                                justifyContent: "space-between",
                                alignItems: "center",
                                gap: "12px",
                              }}
                            >
                              <strong>Finding risk score</strong>
                              <RiskBadge level={message.riskLevel} />
                            </div>

                            <div
                              style={{
                                marginTop: "9px",
                                fontSize: "24px",
                                fontWeight: 700,
                              }}
                            >
                              {message.riskScore}/100
                            </div>

                            <p
                              style={{
                                marginTop: "8px",
                                fontSize: "0.85rem",
                                opacity: 0.85,
                              }}
                            >
                              {message.riskExplanation}
                            </p>

                            <p
                              style={{
                                marginTop: "9px",
                                fontSize: "0.75rem",
                                opacity: 0.65,
                              }}
                            >
                              Prototype heuristic score based on severity and
                              finding status; not a probability or validated
                              industry risk rating.
                            </p>
                          </div>
                        )}
                    </div>
                  ))}

                  {analystLoading && (
                    <div
                      style={{
                        alignSelf: "flex-start",
                        padding: "12px",
                        borderRadius: "10px",
                        background: "var(--panel-background, #111827)",
                      }}
                    >
                      Analyst is reviewing your findings...
                    </div>
                  )}
                </div>

                <div>
                  <strong style={{ display: "block", marginBottom: "10px" }}>
                    Suggested questions
                  </strong>

                  <div
                    style={{
                      display: "flex",
                      flexWrap: "wrap",
                      gap: "8px",
                    }}
                  >
                    {suggestedQuestions.map((question) => (
                      <button
                        key={question}
                        type="button"
                        className="secondary-button"
                        disabled={analystLoading}
                        onClick={() => sendAnalystMessage(question)}
                      >
                        {question}
                      </button>
                    ))}
                  </div>
                </div>
              </>
            )}

            {analystError && (
              <div className="error-message" role="alert">
                <strong>Analyst request failed</strong>
                <p>{analystError}</p>
              </div>
            )}

            <form
              onSubmit={handleAnalystSubmit}
              style={{
                display: "flex",
                gap: "10px",
                alignItems: "stretch",
                flexWrap: "wrap",
              }}
            >
              <input
                type="text"
                value={analystQuestion}
                onChange={(event) => setAnalystQuestion(event.target.value)}
                placeholder={
                  scan
                    ? "Ask about your security findings..."
                    : "Run a scan to start chatting..."
                }
                maxLength={1000}
                disabled={!scan || analystLoading}
                style={{ flex: "1 1 250px", minWidth: 0 }}
              />

              <button
                className="primary-button"
                type="submit"
                disabled={
                  !scan || analystLoading || !analystQuestion.trim()
                }
              >
                {analystLoading ? "Analyzing..." : "Send message →"}
              </button>
            </form>

            <p style={{ fontSize: "0.82rem", opacity: 0.75 }}>
              Demo limitation: responses are generated by deterministic local
              rules. Always verify security recommendations against your real
              AWS configuration.
            </p>
          </div>
        </section>

        <footer className="footer">
          <span>SentinelAI · Cloud Security MVP</span>
          <span>Built for security visibility and analysis</span>
        </footer>
      </main>
    </div>
  );
}

export default App;
