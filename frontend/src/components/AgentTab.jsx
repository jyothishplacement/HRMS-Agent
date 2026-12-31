import { useState, useEffect, useCallback } from "react";
import { getAuditLogs } from "../api";
import FilterToolbar from "./FilterToolbar";

const AGENTS = [
  "All", "ticket_orchestrator", "ticket_triage",
  "policy_knowledge", "employee_info", "hr_resolution", "payroll_support",
  "quality_validation", "project_management", "analytics",
];

const WORKING_MODES = ["All", "fixed_workflow", "human_approval", "autonomous", "task_decomposition"];

const FIXED_STEPS = new Set(["intake", "triage", "route", "close", "synthesize", "validate"]);

const AUTONOMOUS_ACTIONS = new Set(["classify", "search_policies", "resolution", "policy_search", "leave_check", "payroll_lookup", "employee_info_check"]);

function matchMode(log, mode) {
  if (mode === "All") return true;
  const action = (log.action || "").toLowerCase();
  const step = (log.step || "").toLowerCase();
  const details = (log.details || "").toLowerCase();
  if (mode === "fixed_workflow") return FIXED_STEPS.has(step);
  if (mode === "human_approval") return action.includes("approval") || action.includes("approved") || action.includes("rejected") || action.includes("sent_back");
  if (mode === "autonomous") return AUTONOMOUS_ACTIONS.has(action) || action.includes("llm_call");
  if (mode === "task_decomposition") return details.includes("multi") || action.includes("route_ticket");
  return true;
}

function matchStatus(log, status) {
  if (status === "All") return true;
  const action = (log.action || "").toLowerCase();
  const details = (log.details || "").toLowerCase();
  const combined = action + " " + details;
  if (status === "completed") return combined.includes("completed") || combined.includes("closed") || combined.includes("case_closed");
  if (status === "failed") return combined.includes("failed") || combined.includes("error") || combined.includes("blocked");
  if (status === "pending") return combined.includes("pending") || combined.includes("approval_required");
  if (status === "stopped") return combined.includes("stopped") || combined.includes("takeover") || combined.includes("override");
  return true;
}

function actionBadge(log) {
  const action = (log.action || "").toLowerCase();
  if (action.includes("error") || action.includes("failed") || action.includes("blocked") || action.includes("denied"))
    return <span className="badge badge-urgent">{log.action}</span>;
  if (action.includes("approv") || action.includes("pending"))
    return <span className="badge badge-pending">{log.action}</span>;
  if (action.includes("completed") || action.includes("closed") || action.includes("case_closed"))
    return <span className="badge badge-closed">{log.action}</span>;
  return <span>{log.action}</span>;
}

function formatDate(iso) {
  if (!iso) return "\u2014";
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  return d.toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata", hour12: true });
}

export default function AgentTab() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [agent, setAgent] = useState("All");
  const [mode, setMode] = useState("All");
  const [status, setStatus] = useState("All");
  const [expanded, setExpanded] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getAuditLogs(500);
      setLogs(res.logs || []);
    } catch { setLogs([]); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  const clearFilters = () => { setAgent("All"); setMode("All"); setStatus("All"); };

  const filtered = logs.filter((l) => {
    if (agent !== "All" && l.actor !== agent && l.step !== agent) return false;
    if (!matchMode(l, mode)) return false;
    if (!matchStatus(l, status)) return false;
    return true;
  });

  const llmCalls = logs.filter((l) => l.action === "llm_call").length;
  const errors = logs.filter((l) => {
    const a = (l.action || "").toLowerCase();
    return a.includes("error") || a.includes("failed");
  }).length;
  const uniqueAgents = new Set(logs.map((l) => l.actor)).size;

  const exportData = filtered.map((l) => ({
    case_id: l.case_id, actor: l.actor, action: l.action,
    step: l.step, details: (l.details || "").slice(0, 200), timestamp: l.timestamp,
  }));

  return (
    <div className="tab-content">
      <h2>Agent Activity</h2>

      <div className="metrics-row">
        <div className="stat-card">
          <div className="stat-value">{logs.length}</div>
          <div className="stat-label">Total Entries</div>
        </div>
        <div className="stat-card stat-card--open">
          <div className="stat-value">{llmCalls}</div>
          <div className="stat-label">LLM Calls</div>
        </div>
        <div className="stat-card stat-card--urgent">
          <div className="stat-value">{errors}</div>
          <div className="stat-label">Errors</div>
        </div>
        <div className="stat-card stat-card--closed">
          <div className="stat-value">{uniqueAgents}</div>
          <div className="stat-label">Unique Agents</div>
        </div>
      </div>

      <div className="tab-filters">
        <div className="form-group">
          <label>Agent</label>
          <select value={agent} onChange={(e) => setAgent(e.target.value)}>
            {AGENTS.map((a) => <option key={a} value={a}>{a === "All" ? "All Agents" : a.replace(/_/g, " ")}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Working Mode</label>
          <select value={mode} onChange={(e) => setMode(e.target.value)}>
            {WORKING_MODES.map((m) => <option key={m} value={m}>{m === "All" ? "All Modes" : m.replace(/_/g, " ")}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Run Status</label>
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            {["All", "completed", "failed", "pending", "stopped"].map((s) => <option key={s} value={s}>{s === "All" ? "All Statuses" : s}</option>)}
          </select>
        </div>
      </div>

      <FilterToolbar
        count={filtered.length}
        total={logs.length}
        label="log entries"
        onClear={clearFilters}
        exportData={exportData}
        exportFilename="agent_activity.csv"
      />

      {loading && <div className="empty-state">Loading audit logs...</div>}

      {!loading && filtered.length === 0 && (
        <div className="empty-state">
          <div className="empty-state-icon">&#129302;</div>
          <p>No matching agent activity</p>
          <p className="text-muted">Try adjusting your filters</p>
        </div>
      )}

      {!loading && filtered.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Case ID</th>
              <th>Agent / Actor</th>
              <th>Action</th>
              <th>Step</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, 50).map((l, i) => {
              const isExp = expanded === i;
              return (
                <tr key={i} onClick={() => setExpanded(isExp ? null : i)} style={{ cursor: "pointer" }}>
                  <td style={{ fontFamily: "monospace", fontSize: "0.72rem", color: "#64748b" }}>
                    {l.case_id}
                    {isExp && (
                      <div style={{ marginTop: 6, fontFamily: "inherit", fontSize: "0.78rem", color: "#6b6b80" }}>
                        <strong>Run:</strong> {l.run_id}<br />
                        <strong>Details:</strong> {l.details || "No details recorded"}
                      </div>
                    )}
                  </td>
                  <td><span className="badge badge-agent">{l.actor}</span></td>
                  <td>{actionBadge(l)}</td>
                  <td>{l.step}</td>
                  <td style={{ fontSize: "0.72rem", color: "#94a3b8" }}>{formatDate(l.timestamp)}</td>
                  <td style={{ fontSize: "0.65rem", color: "#94a3b8" }}>{isExp ? "&#9650;" : "&#9660;"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </div>
  );
}