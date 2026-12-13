
import { useCallback, useEffect, useMemo, useState } from "react";
import "./InvestigationWorkspace.css";

const API_URL = "http://127.0.0.1:8000";

const STATUSES = ["OPEN", "IN_PROGRESS", "COMPLETED"];

const CLASSIFICATIONS = [
  "CONFIRMED_FACT",
  "HYPOTHESIS",
  "RECOMMENDATION",
];

const EVIDENCE_SOURCES = [
  "MOCK",
  "LOG",
  "CONFIGURATION",
  "OBSERVATION",
];

async function apiRequest(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((item) => item.msg).join(", ")
      : data.detail || "The investigation request failed.";

    throw new Error(detail);
  }

  return data;
}

function formatDate(value) {
  if (!value) return "Date unavailable";

  const date = new Date(value);

  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString();
}

function StatusBadge({ status }) {
  return (
    <span className={`investigation-status status-${status?.toLowerCase()}`}>
      {status?.replace("_", " ") || "UNKNOWN"}
    </span>
  );
}

function ClassificationBadge({ classification }) {
  return (
    <span className={`classification-badge classification-${classification?.toLowerCase()}`}>
      {classification?.replace("_", " ") || "UNCLASSIFIED"}
    </span>
  );
}

export default function InvestigationWorkspace() {
  const [findings, setFindings] = useState([]);
  const [investigations, setInvestigations] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [detail, setDetail] = useState(null);

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [filter, setFilter] = useState("ALL");

  const [findingId, setFindingId] = useState("");
  const [title, setTitle] = useState("");
  const [objective, setObjective] = useState("");

  const [noteContent, setNoteContent] = useState("");
  const [noteClassification, setNoteClassification] = useState("HYPOTHESIS");

  const [evidenceTitle, setEvidenceTitle] = useState("");
  const [evidenceDescription, setEvidenceDescription] = useState("");
  const [evidenceClassification, setEvidenceClassification] =
    useState("CONFIRMED_FACT");
  const [evidenceSource, setEvidenceSource] = useState("MOCK");
  const [evidenceReference, setEvidenceReference] = useState("");

  const [statusNote, setStatusNote] = useState("");

  const loadWorkspace = useCallback(async (preferredId = null) => {
    setLoading(true);
    setError("");

    try {
      const [findingData, investigationData] = await Promise.all([
        apiRequest(`${API_URL}/findings/`),
        apiRequest(`${API_URL}/investigations/`),
      ]);

      const findingItems = findingData.findings ?? [];
      const investigationItems = investigationData.investigations ?? [];

      setFindings(findingItems);
      setInvestigations(investigationItems);

      const requestedId = preferredId ?? selectedId;
      const nextId = investigationItems.some(
        (item) => item.id === requestedId,
      )
        ? requestedId
        : investigationItems[0]?.id ?? null;

      setSelectedId(nextId);
      return nextId;
    } catch (err) {
      setError(
        err instanceof TypeError
          ? "Cannot connect to the API. Make sure the backend is running."
          : err.message,
      );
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
      const data = await apiRequest(`${API_URL}/investigations/${id}`);
      setDetail(data);
    } catch (err) {
      setError(
        err instanceof TypeError
          ? "Cannot connect to the API. Check that the backend is running."
          : err.message,
      );
      setDetail(null);
    } finally {
      setDetailLoading(false);
    }
  }, []);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  useEffect(() => {
    if (selectedId !== null) {
      loadDetail(selectedId);
    } else {
      setDetail(null);
    }
  }, [selectedId, loadDetail]);

  const counts = useMemo(() => {
    const result = {
      ALL: investigations.length,
      OPEN: 0,
      IN_PROGRESS: 0,
      COMPLETED: 0,
    };

    investigations.forEach((item) => {
      if (result[item.status] !== undefined) {
        result[item.status] += 1;
      }
    });

    return result;
  }, [investigations]);

  const visibleInvestigations = useMemo(
    () =>
      filter === "ALL"
        ? investigations
        : investigations.filter((item) => item.status === filter),
    [investigations, filter],
  );

  async function refreshDetail(id = selectedId) {
    await loadWorkspace(id);
    if (id !== null) await loadDetail(id);
  }

  async function createInvestigation(event) {
    event.preventDefault();

    if (!findingId || title.trim().length < 3 || saving) return;

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      const data = await apiRequest(
        `${API_URL}/investigations/findings/${findingId}`,
        {
          method: "POST",
          body: JSON.stringify({
            title: title.trim(),
            objective: objective.trim(),
          }),
        },
      );

      const newId = data.investigation.id;

      setTitle("");
      setObjective("");
      setSuccess("Investigation created successfully.");

      await refreshDetail(newId);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function updateStatus(nextStatus) {
    if (!detail || saving) return;

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await apiRequest(
        `${API_URL}/investigations/${detail.id}/status`,
        {
          method: "PATCH",
          body: JSON.stringify({
            status: nextStatus,
            note: statusNote.trim(),
          }),
        },
      );

      setStatusNote("");
      setSuccess(`Investigation status changed to ${nextStatus}.`);

      await refreshDetail(detail.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function addNote(event) {
    event.preventDefault();

    if (!detail || !noteContent.trim() || saving) return;

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await apiRequest(
        `${API_URL}/investigations/${detail.id}/notes`,
        {
          method: "POST",
          body: JSON.stringify({
            content: noteContent.trim(),
            classification: noteClassification,
          }),
        },
      );

      setNoteContent("");
      setSuccess("Analyst note added successfully.");

      await refreshDetail(detail.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function addEvidence(event) {
    event.preventDefault();

    if (
      !detail ||
      evidenceTitle.trim().length < 3 ||
      !evidenceDescription.trim() ||
      saving
    ) {
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await apiRequest(
        `${API_URL}/investigations/${detail.id}/evidence`,
        {
          method: "POST",
          body: JSON.stringify({
            title: evidenceTitle.trim(),
            description: evidenceDescription.trim(),
            classification: evidenceClassification,
            source_type: evidenceSource,
            source_reference: evidenceReference.trim(),
          }),
        },
      );

      setEvidenceTitle("");
      setEvidenceDescription("");
      setEvidenceReference("");
      setSuccess("Evidence added successfully.");

      await refreshDetail(detail.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  function allowedTransitions(status) {
    if (status === "OPEN") return ["IN_PROGRESS"];
    if (status === "IN_PROGRESS") return ["OPEN", "COMPLETED"];
    return [];
  }

  function findingLabel(finding) {
    const description =
      finding.title ||
      finding.resource ||
      finding.description ||
      finding.check_name ||
      `Finding #${finding.id}`;

    return `#${finding.id} — ${description}`;
  }

  return (
    <section className="panel investigation-panel" id="investigations">
      <div className="panel-heading investigation-heading">
        <div>
          <p className="eyebrow">INCIDENT RESPONSE WORKSPACE</p>
          <h2>Security investigations</h2>
          <p>
            Investigate findings, preserve evidence, document analysis,
            and maintain an investigation timeline.
          </p>
        </div>

        <button
          type="button"
          className="secondary-button"
          onClick={() => refreshDetail()}
          disabled={loading || saving}
        >
          {loading ? "Refreshing..." : "↻ Refresh"}
        </button>
      </div>

      <div className="investigation-demo-notice">
        <strong>LOCAL DEVELOPMENT MODE</strong>
        <span>
          Investigation records are stored locally. Mock evidence is not
          proof of a real cloud security incident.
        </span>
      </div>

      {error && (
        <div className="error-message" role="alert">
          <strong>Request failed</strong>
          <p>{error}</p>
        </div>
      )}

      {success && (
        <div className="investigation-success" role="status">
          {success}
        </div>
      )}

      <div className="investigation-summary">
        {STATUSES.map((status) => (
          <button
            type="button"
            key={status}
            className={`investigation-summary-card ${
              filter === status ? "selected" : ""
            }`}
            onClick={() => setFilter(filter === status ? "ALL" : status)}
          >
            <span>{status.replace("_", " ")}</span>
            <strong>{counts[status]}</strong>
          </button>
        ))}

        <button
          type="button"
          className={`investigation-summary-card ${
            filter === "ALL" ? "selected" : ""
          }`}
          onClick={() => setFilter("ALL")}
        >
          <span>ALL INVESTIGATIONS</span>
          <strong>{counts.ALL}</strong>
        </button>
      </div>

      <div className="investigation-create">
        <h3>Create investigation</h3>
        <p>Link a new investigation to an existing security finding.</p>

        {findings.length === 0 ? (
          <p className="investigation-empty">
            No findings are available. Create or load a finding first.
          </p>
        ) : (
          <form onSubmit={createInvestigation}>
            <label htmlFor="investigation-finding">Security finding</label>
            <select
              id="investigation-finding"
              value={findingId}
              onChange={(event) => setFindingId(event.target.value)}
              required
            >
              <option value="">Select a finding</option>
              {findings.map((finding) => (
                <option key={finding.id} value={finding.id}>
                  {findingLabel(finding)}
                </option>
              ))}
            </select>

            <label htmlFor="investigation-title">Investigation title</label>
            <input
              id="investigation-title"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Example: Investigate public S3 bucket"
              minLength={3}
              maxLength={150}
              required
            />

            <label htmlFor="investigation-objective">Objective</label>
            <textarea
              id="investigation-objective"
              value={objective}
              onChange={(event) => setObjective(event.target.value)}
              placeholder="What are you trying to establish?"
              maxLength={2000}
              rows={3}
            />

            <button
              type="submit"
              className="primary-button"
              disabled={saving || !findingId || title.trim().length < 3}
            >
              {saving ? "Creating..." : "Create investigation"}
            </button>
          </form>
        )}
      </div>

      <div className="investigation-layout">
        <div className="investigation-list">
          <div className="investigation-list-heading">
            <h3>Investigation records</h3>
            <span>{visibleInvestigations.length} records</span>
          </div>

          {loading ? (
            <p className="investigation-empty">Loading investigations...</p>
          ) : visibleInvestigations.length === 0 ? (
            <p className="investigation-empty">
              No investigations found for this filter.
            </p>
          ) : (
            visibleInvestigations.map((item) => (
              <button
                type="button"
                key={item.id}
                className={`investigation-list-item ${
                  selectedId === item.id ? "selected" : ""
                }`}
                onClick={() => setSelectedId(item.id)}
              >
                <span className="investigation-record-id">
                  INVESTIGATION #{item.id}
                </span>
                <strong>{item.title}</strong>
                <span>Finding #{item.finding_id}</span>
                <StatusBadge status={item.status} />
                <small>Updated {formatDate(item.updated_at)}</small>
              </button>
            ))
          )}
        </div>

        <div className="investigation-detail">
          {detailLoading ? (
            <p className="investigation-empty">Loading investigation...</p>
          ) : !detail ? (
            <div className="investigation-empty">
              <h3>No investigation selected</h3>
              <p>Create an investigation or select an existing record.</p>
            </div>
          ) : (
            <>
              <div className="investigation-detail-header">
                <div>
                  <p className="eyebrow">INVESTIGATION #{detail.id}</p>
                  <h3>{detail.title}</h3>
                  <p>Linked finding #{detail.finding_id}</p>
                </div>
                <StatusBadge status={detail.status} />
              </div>

              <div className="investigation-objective">
                <strong>Investigation objective</strong>
                <p>{detail.objective || "No objective provided."}</p>
              </div>

              <div className="investigation-meta">
                <span>Created: {formatDate(detail.created_at)}</span>
                <span>Updated: {formatDate(detail.updated_at)}</span>
              </div>

              <div className="investigation-section">
                <h4>Investigation status</h4>
                <p>
                  Only valid status transitions are offered. Completed
                  investigations are terminal.
                </p>

                {allowedTransitions(detail.status).length > 0 ? (
                  <>
                    <label htmlFor="investigation-status-note">
                      Transition note (optional)
                    </label>
                    <textarea
                      id="investigation-status-note"
                      rows={2}
                      value={statusNote}
                      onChange={(event) => setStatusNote(event.target.value)}
                      maxLength={2000}
                      placeholder="Explain this status change..."
                    />

                    <div className="investigation-actions">
                      {allowedTransitions(detail.status).map((status) => (
                        <button
                          type="button"
                          className="secondary-button"
                          key={status}
                          disabled={saving}
                          onClick={() => updateStatus(status)}
                        >
                          Move to {status.replace("_", " ")}
                        </button>
                      ))}
                    </div>
                  </>
                ) : (
                  <p className="investigation-empty">
                    This investigation is completed. No further status
                    transitions are available.
                  </p>
                )}
              </div>

              <div className="investigation-section">
                <h4>Analyst notes ({detail.notes?.length ?? 0})</h4>

                <form onSubmit={addNote}>
                  <label htmlFor="note-classification">Classification</label>
                  <select
                    id="note-classification"
                    value={noteClassification}
                    onChange={(event) =>
                      setNoteClassification(event.target.value)
                    }
                  >
                    {CLASSIFICATIONS.map((item) => (
                      <option key={item} value={item}>
                        {item.replace("_", " ")}
                      </option>
                    ))}
                  </select>

                  <label htmlFor="note-content">Analyst note</label>
                  <textarea
                    id="note-content"
                    rows={3}
                    value={noteContent}
                    onChange={(event) => setNoteContent(event.target.value)}
                    maxLength={5000}
                    placeholder="Record an observation, hypothesis, or recommendation..."
                    required
                  />

                  <button
                    type="submit"
                    className="primary-button"
                    disabled={saving || !noteContent.trim()}
                  >
                    Add analyst note
                  </button>
                </form>

                <div className="investigation-records">
                  {detail.notes?.length ? (
                    detail.notes.map((note) => (
                      <article className="investigation-record" key={note.id}>
                        <div className="investigation-record-heading">
                          <ClassificationBadge
                            classification={note.classification}
                          />
                          <small>{formatDate(note.created_at)}</small>
                        </div>
                        <p>{note.content}</p>
                      </article>
                    ))
                  ) : (
                    <p className="investigation-empty">No notes recorded yet.</p>
                  )}
                </div>
              </div>

              <div className="investigation-section">
                <h4>Evidence ({detail.evidence?.length ?? 0})</h4>

                <form onSubmit={addEvidence}>
                  <label htmlFor="evidence-title">Evidence title</label>
                  <input
                    id="evidence-title"
                    value={evidenceTitle}
                    onChange={(event) => setEvidenceTitle(event.target.value)}
                    minLength={3}
                    maxLength={150}
                    placeholder="Example: Security group configuration"
                    required
                  />

                  <label htmlFor="evidence-description">Description</label>
                  <textarea
                    id="evidence-description"
                    rows={3}
                    value={evidenceDescription}
                    onChange={(event) =>
                      setEvidenceDescription(event.target.value)
                    }
                    maxLength={5000}
                    placeholder="Describe what this evidence contains..."
                    required
                  />

                  <label htmlFor="evidence-classification">
                    Classification
                  </label>
                  <select
                    id="evidence-classification"
                    value={evidenceClassification}
                    onChange={(event) =>
                      setEvidenceClassification(event.target.value)
                    }
                  >
                    {CLASSIFICATIONS.map((item) => (
                      <option key={item} value={item}>
                        {item.replace("_", " ")}
                      </option>
                    ))}
                  </select>

                  <label htmlFor="evidence-source">Evidence source</label>
                  <select
                    id="evidence-source"
                    value={evidenceSource}
                    onChange={(event) => setEvidenceSource(event.target.value)}
                  >
                    {EVIDENCE_SOURCES.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>

                  <label htmlFor="evidence-reference">
                    Source reference (optional)
                  </label>
                  <input
                    id="evidence-reference"
                    value={evidenceReference}
                    onChange={(event) =>
                      setEvidenceReference(event.target.value)
                    }
                    maxLength={500}
                    placeholder="File name, log reference, or observation ID"
                  />

                  <button
                    type="submit"
                    className="primary-button"
                    disabled={
                      saving ||
                      evidenceTitle.trim().length < 3 ||
                      !evidenceDescription.trim()
                    }
                  >
                    Add evidence
                  </button>
                </form>

                <div className="investigation-records">
                  {detail.evidence?.length ? (
                    detail.evidence.map((item) => (
                      <article className="investigation-record" key={item.id}>
                        <div className="investigation-record-heading">
                          <strong>{item.title}</strong>
                          <ClassificationBadge
                            classification={item.classification}
                          />
                        </div>
                        <p>{item.description}</p>
                        <div className="investigation-evidence-meta">
                          <span>Source: {item.source_type}</span>
                          {item.source_reference && (
                            <span>Reference: {item.source_reference}</span>
                          )}
                          <small>{formatDate(item.created_at)}</small>
                        </div>
                      </article>
                    ))
                  ) : (
                    <p className="investigation-empty">
                      No evidence has been added yet.
                    </p>
                  )}
                </div>
              </div>

              <div className="investigation-section">
                <h4>Investigation timeline ({detail.events?.length ?? 0})</h4>

                {detail.events?.length ? (
                  <div className="investigation-timeline">
                    {[...detail.events].reverse().map((event) => (
                      <article
                        className="investigation-timeline-item"
                        key={event.id}
                      >
                        <span className="timeline-dot" />
                        <div>
                          <strong>{event.event_type.replace("_", " ")}</strong>
                          <p>{event.description}</p>
                          <small>{formatDate(event.created_at)}</small>
                        </div>
                      </article>
                    ))}
                  </div>
                ) : (
                  <p className="investigation-empty">
                    No timeline events recorded.
                  </p>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </section>
  );
}
