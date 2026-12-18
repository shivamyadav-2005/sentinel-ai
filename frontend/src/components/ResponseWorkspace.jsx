import { useEffect, useState } from "react";
import "./ResponseWorkspace.css";

const API_URL = "http://127.0.0.1:8000";

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      ...options.headers,
    },
    ...options,
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : data.error?.message || "The request could not be completed.",
    );
  }

  return data;
}

export default function ResponseWorkspace() {
  const [investigations, setInvestigations] = useState([]);
  const [plans, setPlans] = useState([]);
  const [selectedPlan, setSelectedPlan] = useState(null);
  const [selectedInvestigation, setSelectedInvestigation] = useState("");
  const [planTitle, setPlanTitle] = useState("S3 security response plan");
  const [reviewer, setReviewer] = useState("");
  const [reviewNote, setReviewNote] = useState("");
  const [rejectionReason, setRejectionReason] = useState("");
  const [simulationNote, setSimulationNote] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadWorkspace() {
    setLoading(true);
    setError("");

    try {
      const [investigationData, planData] = await Promise.all([
        apiRequest("/investigations/"),
        apiRequest("/response/plans"),
      ]);

      setInvestigations(investigationData.investigations ?? []);
      setPlans(Array.isArray(planData) ? planData : (planData.plans ?? []));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadWorkspace();
  }, []);

  async function loadPlan(planId) {
    setError("");
    setSuccess("");

    try {
      const data = await apiRequest(`/response/plans/${planId}`);
      setSelectedPlan(data.plan ?? data);
    } catch (err) {
      setError(err.message);
    }
  }

  async function createPlan(event) {
    event.preventDefault();

    if (!selectedInvestigation) {
      setError("Select an investigation first.");
      return;
    }

    setError("");
    setSuccess("");

    try {
      const data = await apiRequest(
        `/response/investigations/${selectedInvestigation}/plans`,
        {
          method: "POST",
          body: JSON.stringify({ title: planTitle }),
        },
      );

      const plan = data.plan ?? data;
      setSelectedPlan(plan);
      setSuccess("Response plan created.");
      await loadWorkspace();
      if (plan.id) await loadPlan(plan.id);
    } catch (err) {
      setError(err.message);
    }
  }

  async function performAction(actionId, operation, body) {
    setError("");
    setSuccess("");

    try {
      await apiRequest(`/response/actions/${actionId}/${operation}`, {
        method: "POST",
        body: JSON.stringify(body),
      });

      setSuccess(`Action ${operation.replace("-", " ")} completed.`);
      if (selectedPlan?.id) await loadPlan(selectedPlan.id);
      await loadWorkspace();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="panel response-workspace" id="response">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">CONTROLLED INCIDENT RESPONSE</p>
          <h2>Response Workspace</h2>
          <p>
            Create response plans, review proposed actions, and record
            controlled simulations.
          </p>
        </div>

        <button
          type="button"
          className="secondary-button"
          onClick={loadWorkspace}
          disabled={loading}
        >
          {loading ? "Refreshing..." : "↻ Refresh"}
        </button>
      </div>

      <div className="response-warning">
        <strong>Development safety notice</strong>
        <p>
          These actions are local workflow simulations only. They do not call
          AWS APIs or change cloud resources. Reviewer names are labels, not
          authenticated identities.
        </p>
      </div>

      {error && <div className="response-message error">{error}</div>}
      {success && <div className="response-message success">{success}</div>}

      <div className="response-grid">
        <div className="response-card">
          <h3>Create a response plan</h3>

          <form onSubmit={createPlan} className="response-form">
            <label htmlFor="response-investigation">Investigation</label>
            <select
              id="response-investigation"
              value={selectedInvestigation}
              onChange={(event) =>
                setSelectedInvestigation(event.target.value)
              }
              required
            >
              <option value="">Select an investigation</option>
              {investigations.map((item) => (
                <option key={item.id} value={item.id}>
                  #{item.id} — {item.title} ({item.status})
                </option>
              ))}
            </select>

            <label htmlFor="response-plan-title">Plan title</label>
            <input
              id="response-plan-title"
              value={planTitle}
              onChange={(event) => setPlanTitle(event.target.value)}
              minLength={3}
              maxLength={150}
              required
            />

            <button className="primary-button" type="submit">
              Create response plan
            </button>
          </form>

          <h3 className="response-subheading">Existing plans</h3>

          {plans.length === 0 ? (
            <p className="response-muted">No response plans created yet.</p>
          ) : (
            <div className="response-plan-list">
              {plans.map((plan) => (
                <button
                  type="button"
                  key={plan.id}
                  className={`response-plan-item ${
                    selectedPlan?.id === plan.id ? "selected" : ""
                  }`}
                  onClick={() => loadPlan(plan.id)}
                >
                  <span>
                    <strong>{plan.title}</strong>
                    <small>Plan #{plan.id}</small>
                  </span>
                  <span className="response-status">
                    {plan.status}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="response-card">
          <h3>Plan details</h3>

          {!selectedPlan ? (
            <p className="response-muted">
              Select an existing plan or create a new one to view its actions.
            </p>
          ) : (
            <>
              <div className="response-plan-heading">
                <div>
                  <strong>{selectedPlan.title}</strong>
                  <small>
                    Plan #{selectedPlan.id} · {selectedPlan.status}
                  </small>
                </div>
              </div>

              <div className="response-actions">
                {(selectedPlan.actions ?? []).map((action) => (
                  <article className="response-action" key={action.id}>
                    <div className="response-action-heading">
                      <strong>{action.title}</strong>
                      <span className="response-status">
                        {action.status}
                      </span>
                    </div>

                    <p>{action.description}</p>
                    <small>
                      Risk: {action.risk_level} · {action.action_key}
                    </small>

                    {action.status === "PENDING_APPROVAL" && (
                      <div className="response-action-controls">
                        <input
                          aria-label="Reviewer name"
                          placeholder="Reviewer label"
                          value={reviewer}
                          onChange={(event) =>
                            setReviewer(event.target.value)
                          }
                        />
                        <input
                          aria-label="Review note"
                          placeholder="Approval note"
                          value={reviewNote}
                          onChange={(event) =>
                            setReviewNote(event.target.value)
                          }
                        />
                        <button
                          type="button"
                          className="primary-button"
                          disabled={reviewer.trim().length < 2}
                          onClick={() =>
                            performAction(action.id, "approve", {
                              reviewer,
                              note: reviewNote,
                            })
                          }
                        >
                          Approve simulation
                        </button>
                        <input
                          aria-label="Rejection reason"
                          placeholder="Reason for rejection"
                          value={rejectionReason}
                          onChange={(event) =>
                            setRejectionReason(event.target.value)
                          }
                        />
                        <button
                          type="button"
                          className="secondary-button"
                          disabled={
                            reviewer.trim().length < 2 ||
                            rejectionReason.trim().length < 3
                          }
                          onClick={() =>
                            performAction(action.id, "reject", {
                              reviewer,
                              reason: rejectionReason,
                            })
                          }
                        >
                          Reject
                        </button>
                      </div>
                    )}

                    {action.status === "APPROVED" && (
                      <div className="response-action-controls">
                        <input
                          aria-label="Simulation note"
                          placeholder="Optional simulation note"
                          value={simulationNote}
                          onChange={(event) =>
                            setSimulationNote(event.target.value)
                          }
                        />
                        <button
                          type="button"
                          className="primary-button"
                          onClick={() =>
                            performAction(action.id, "simulate", {
                              confirmed: true,
                              note: simulationNote,
                            })
                          }
                        >
                          Run local simulation
                        </button>
                      </div>
                    )}

                    {action.simulation_result && (
                      <div className="response-simulation-result">
                        {action.simulation_result}
                      </div>
                    )}
                  </article>
                ))}
              </div>

              <h3 className="response-subheading">Audit timeline</h3>

              {(selectedPlan.events ?? []).length === 0 ? (
                <p className="response-muted">No events recorded.</p>
              ) : (
                <ol className="response-events">
                  {selectedPlan.events.map((event) => (
                    <li key={event.id}>
                      <strong>{event.event_type}</strong>
                      <p>{event.description}</p>
                      <small>
                        {event.actor} · {event.created_at}
                      </small>
                    </li>
                  ))}
                </ol>
              )}
            </>
          )}
        </div>
      </div>
    </section>
  );
}