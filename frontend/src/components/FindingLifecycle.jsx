import { useCallback, useEffect, useMemo, useState } from "react";
import "./FindingLifecycle.css";

const API_URL = "http://127.0.0.1:8000";

const STATUSES = ["OPEN", "ACKNOWLEDGED", "IN_PROGRESS", "RESOLVED"];

const TRANSITIONS = {
  OPEN: ["ACKNOWLEDGED"],
  ACKNOWLEDGED: ["OPEN", "IN_PROGRESS"],
  IN_PROGRESS: ["OPEN", "ACKNOWLEDGED", "RESOLVED"],
  RESOLVED: [],
};

async function readApiResponse(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((item) => item.msg).join(", ")
      : data.detail || "The Finding Lifecycle request failed.";
    throw new Error(detail);
  }
  return data;
}

function formatDate(value) {
  if (!value) return "Date unavailable";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function StatusBadge({ status }) {
  return <span className={`lifecycle-status lifecycle-status-${status?.toLowerCase() || "unknown"}`}>{status || "UNKNOWN"}</span>;
}

export default function FindingLifecycle() {
  const [findings, setFindings] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [filter, setFilter] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadFindings = useCallback(async (preferredId = null) => {
    setLoading(true);
    setError("");
    try {
      const data = await readApiResponse(await fetch(`${API_URL}/findings/`));
      const items = data.findings ?? [];
      setFindings(items);
      const nextId = preferredId ?? selectedId;
      const stillExists = items.some((item) => item.id === nextId);
      const idToSelect = stillExists ? nextId : (items[0]?.id ?? null);
      setSelectedId(idToSelect);
      return idToSelect;
    } catch (err) {
      setError(err instanceof TypeError
        ? "Cannot connect to the API. Make sure the backend is running."
        : err.message);
      return null;
    } finally {
      setLoading(false);
    }
  }, [selectedId]);

  const loadDetail = useCallback(async (id) => {
    if (id === null || id === undefined) {
      setDetail(null);
      return;
    }
    setDetailLoading(true);
    setError("");
    try {
      const data = await readApiResponse(await fetch(`${API_URL}/findings/${id}`));
      setDetail(data);
      setNote("");
    } catch (err) {
      setError(err instanceof TypeError
        ? "Cannot connect to the API. Make sure the backend is running."
        : err.message);
      setDetail(null);
    } finally {
      setDetailLoading(false);
    }
  }, []);

  useEffect(() => {
    loadFindings();
  }, [loadFindings]);

  useEffect(() => {
    if (selectedId !== null) loadDetail(selectedId);
    else setDetail(null);
  }, [selectedId, loadDetail]);

  const counts = useMemo(() => {
    const result = { ALL: findings.length };
    STATUSES.forEach((status) => {
      result[status] = findings.filter((item) => item.status === status).length;
    });
    return result;
  }, [findings]);

  const visibleFindings = useMemo(
    () => filter === "ALL" ? findings : findings.filter((item) => item.status === filter),
    [findings, filter],
  );

  async function updateStatus(nextStatus) {
    if (!detail || saving) return;
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      await readApiResponse(await fetch(`${API_URL}/findings/${detail.id}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ status: nextStatus, note: note.trim() }),
      }));
      setSuccess(`Finding #${detail.id} updated to ${nextStatus}.`);
      const refreshed = await readApiResponse(await fetch(`${API_URL}/findings/${detail.id}`));
      setDetail(refreshed);
      setNote("");
      const listData = await readApiResponse(await fetch(`${API_URL}/findings/`));
      setFindings(listData.findings ?? []);
    } catch (err) {
      setError(err instanceof TypeError
        ? "Cannot connect to the API. Make sure the backend is running."
        : err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="panel lifecycle-panel" id="lifecycle">
      <div className="panel-heading lifecycle-heading">
        <div>
          <p className="eyebrow">FINDING OPERATIONS</p>
          <h2>Finding lifecycle</h2>
          <p>Track ownership progress, record status changes, and review the audit trail.</p>
        </div>
        <button className="secondary-button" type="button" onClick={() => loadFindings(selectedId)} disabled={loading || saving}>
          {loading ? "Refreshing..." : "↻ Refresh findings"}
        </button>
      </div>

      <div className="lifecycle-summary">
        {STATUSES.map((status) => (
          <button
            type="button"
            key={status}
            className={`lifecycle-summary-card ${filter === status ? "selected" : ""}`}
            onClick={() => setFilter(filter === status ? "ALL" : status)}
          >
            <span>{status.replace("_", " ")}</span>
            <strong>{counts[status] ?? 0}</strong>
          </button>
        ))}
      </div>

      <div className="lifecycle-filter-row">
        <div>
          <strong>Tracked findings</strong>
          <small>{visibleFindings.length} shown · {findings.length} total</small>
        </div>
        <label className="lifecycle-filter">
          Filter
          <select value={filter} onChange={(event) => setFilter(event.target.value)}>
            <option value="ALL">All statuses</option>
            {STATUSES.map((status) => <option key={status} value={status}>{status.replace("_", " ")}</option>)}
          </select>
        </label>
      </div>

      {error && <div className="error-message lifecycle-message" role="alert"><strong>Lifecycle request failed</strong><p>{error}</p></div>}
      {success && <div className="lifecycle-success" role="status">{success}</div>}

      {loading && findings.length === 0 ? (
        <div className="lifecycle-empty">Loading tracked findings...</div>
      ) : findings.length === 0 ? (
        <div className="lifecycle-empty">
          <strong>No tracked findings yet</strong>
          <p>Run a mock security scan. WARNING findings will be registered here automatically.</p>
        </div>
      ) : (
        <div className="lifecycle-layout">
          <div className="lifecycle-list" aria-label="Tracked findings">
            {visibleFindings.length === 0 ? (
              <div className="lifecycle-empty compact">No findings match this status.</div>
            ) : visibleFindings.map((item) => (
              <button
                type="button"
                key={item.id}
                className={`lifecycle-finding-item ${selectedId === item.id ? "active" : ""}`}
                onClick={() => setSelectedId(item.id)}
              >
                <span className="lifecycle-item-top">
                  <strong>#{item.id} · {item.check.replaceAll("_", " ")}</strong>
                  <StatusBadge status={item.status} />
                </span>
                <span className="lifecycle-item-bucket">{item.bucket_name}</span>
                <span className="lifecycle-item-meta">{item.region} · {item.source}</span>
              </button>
            ))}
          </div>

          <div className="lifecycle-detail">
            {detailLoading ? (
              <div className="lifecycle-empty">Loading finding details...</div>
            ) : !detail ? (
              <div className="lifecycle-empty">Select a finding to inspect its details.</div>
            ) : (
              <>
                <div className="lifecycle-detail-title">
                  <div>
                    <p className="eyebrow">FINDING #{detail.id}</p>
                    <h3>{detail.check.replaceAll("_", " ")}</h3>
                    <p>{detail.bucket_name}</p>
                  </div>
                  <StatusBadge status={detail.status} />
                </div>

                <div className="lifecycle-detail-grid">
                  <div><span>Severity</span><strong>{detail.finding?.severity ?? "N/A"}</strong></div>
                  <div><span>Risk score</span><strong>{detail.finding?.risk_score ?? "N/A"}/100</strong></div>
                  <div><span>Risk level</span><strong>{detail.finding?.risk_level ?? "N/A"}</strong></div>
                  <div><span>Region</span><strong>{detail.region}</strong></div>
                </div>

                <div className="lifecycle-description">
                  <strong>Finding</strong>
                  <p>{detail.finding?.message ?? "No finding message provided."}</p>
                  {detail.finding?.explanation && <><strong>Explanation</strong><p>{detail.finding.explanation}</p></>}
                  {detail.finding?.potential_impact && <><strong>Potential impact</strong><p>{detail.finding.potential_impact}</p></>}
                </div>

                {Array.isArray(detail.finding?.remediation) && detail.finding.remediation.length > 0 && (
                  <div className="lifecycle-description">
                    <strong>Recommended remediation</strong>
                    <ol>{detail.finding.remediation.map((step, index) => <li key={index}>{step}</li>)}</ol>
                  </div>
                )}

                <div className="lifecycle-update">
                  <strong>Update status</strong>
                  <p>Only valid transitions from the current status are available.</p>
                  <label htmlFor={`lifecycle-note-${detail.id}`}>Audit note (optional)</label>
                  <textarea
                    id={`lifecycle-note-${detail.id}`}
                    value={note}
                    onChange={(event) => setNote(event.target.value)}
                    maxLength={2000}
                    rows={3}
                    placeholder="Describe the review or remediation action..."
                    disabled={saving || detail.status === "RESOLVED"}
                  />
                  <small>{note.length}/2000 characters</small>
                  <div className="lifecycle-actions">
                    {(TRANSITIONS[detail.status] ?? []).map((status) => (
                      <button
                        type="button"
                        className="secondary-button"
                        key={status}
                        disabled={saving}
                        onClick={() => updateStatus(status)}
                      >
                        {saving ? "Saving..." : `Move to ${status.replace("_", " ")}`}
                      </button>
                    ))}
                    {detail.status === "RESOLVED" && <span className="lifecycle-locked">Resolved findings cannot be reopened.</span>}
                  </div>
                </div>

                <div className="lifecycle-audit">
                  <div className="lifecycle-audit-heading">
                    <strong>Audit history</strong>
                    <span>{detail.events?.length ?? 0} event(s)</span>
                  </div>
                  {!detail.events?.length ? (
                    <p className="lifecycle-audit-empty">No audit events recorded.</p>
                  ) : (
                    <ol className="lifecycle-timeline">
                      {detail.events.map((event) => (
                        <li key={event.id}>
                          <div className="lifecycle-event-top">
                            <strong>{event.previous_status ?? "CREATED"} → {event.new_status}</strong>
                            <time>{formatDate(event.created_at)}</time>
                          </div>
                          <p>{event.note || "No note provided."}</p>
                        </li>
                      ))}
                    </ol>
                  )}
                </div>

                <div className="lifecycle-timestamps">
                  <span>Created: {formatDate(detail.created_at)}</span>
                  <span>Updated: {formatDate(detail.updated_at)}</span>
                  <span>Last seen: {formatDate(detail.last_seen_at)}</span>
                </div>
                <p className="lifecycle-disclaimer">These records originate from SentinelAI's local mock-data workflow. They do not represent live AWS findings.</p>
              </>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
