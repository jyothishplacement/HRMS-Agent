import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";
import { getAuditLogs } from "../api";

const MODE_LABELS = {
  "": "All modes",
  fixed_workflow: "Fixed workflow",
  human_approval: "Human approval",
  autonomous: "Autonomous",
  task_decomposition: "Tasks",
};

const FIXED_STEPS = new Set(["intake", "triage", "route", "close", "synthesize", "validate"]);
const AUTONOMOUS_ACTIONS = new Set(["classify", "search_policies", "resolution", "policy_search", "leave_check", "payroll_lookup", "employee_info_check", "llm_call"]);

function matchMode(log, mode) {
  if (!mode) return true;
  const action = (log.action || "").toLowerCase();
  const step = (log.step || "").toLowerCase();
  const details = (log.details || "").toLowerCase();
  if (mode === "fixed_workflow") return FIXED_STEPS.has(step);
  if (mode === "human_approval") return action.includes("approval") || action.includes("approved") || action.includes("rejected") || action.includes("sent_back");
  if (mode === "autonomous") return AUTONOMOUS_ACTIONS.has(action);
  if (mode === "task_decomposition") return details.includes("multi") || action.includes("route_ticket");
  return true;
}

function formatDate(iso) {
  if (!iso) return "\u2014";
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  return d.toLocaleString("en-GB", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
}

function AgentActivityTab() {
  const { isLoggedIn } = useAuth();
  const [allLogs, setAllLogs] = useState([]);
  const [agentFilter, setAgentFilter] = useState("");
  const [modeFilter, setModeFilter] = useState("");
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getAuditLogs(200);
      setAllLogs(res.logs || []);
    } catch (err) {
      console.error("Error loading agent activity:", err);
      setAllLogs([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isLoggedIn) load();
  }, [isLoggedIn, load]);

  const agents = [...new Set(allLogs.map((r) => r.actor).filter(Boolean))].sort();

  const filtered = allLogs.filter((l) => {
    if (agentFilter && l.actor !== agentFilter) return false;
    if (!matchMode(l, modeFilter)) return false;
    return true;
  });

  const clearFilters = () => {
    setAgentFilter("");
    setModeFilter("");
  };

  return (
    <div style={{ padding: "2rem 2.5rem" }}>
      <h2>Agent Activity</h2>

      <div style={{ background: "#faf5f0", border: "1px solid #ebe3da", borderRadius: 12, padding: "1.5rem", marginBottom: "1.5rem" }}>
        <h3 style={{ margin: "0 0 1rem 0", fontSize: "0.88rem", color: "#3d3d56" }}>Filter by Agent & Working Mode</h3>

        <div style={{ display: "grid", gap: "0.5rem", gridTemplateColumns: "1fr 1fr" }}>
          <div>
            <select
              value={agentFilter}
              onChange={(e) => setAgentFilter(e.target.value)}
              style={{ width: "100%", padding: "0.5rem 0.625rem", border: "1px solid #ebe3da", borderRadius: 6, fontSize: "0.82rem", background: "#fff", color: "#1a1a2e" }}
            >
              <option value="">All agents</option>
              {agents.map((a) => (
                <option key={a} value={a}>{a}</option>
              ))}
            </select>
          </div>
          <div>
            <select
              value={modeFilter}
              onChange={(e) => setModeFilter(e.target.value)}
              style={{ width: "100%", padding: "0.5rem 0.625rem", border: "1px solid #ebe3da", borderRadius: 6, fontSize: "0.82rem", background: "#fff", color: "#1a1a2e" }}
            >
              {Object.entries(MODE_LABELS).map(([key, label]) => (
                <option key={key} value={key}>{label}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
        <button
          onClick={clearFilters}
          style={{
            padding: "0.5rem 1rem", border: "1px solid #ebe3da", borderRadius: 6,
            background: "transparent", color: "#3d3d56", fontSize: "0.82rem", cursor: "pointer"
          }}
        >
          Clear
        </button>
        <button
          onClick={load}
          style={{
            padding: "0.5rem 1rem", border: "1px solid #e8603c", borderRadius: 6,
            background: "#e8603c", color: "#fff", fontSize: "0.82rem", fontWeight: 600, cursor: "pointer"
          }}
          disabled={loading}
        >
          {loading ? "Loading..." : "Refresh"}
        </button>
      </div>

      <div style={{ background: "#faf5f0", border: "1px solid #ebe3da", borderRadius: 12, padding: "1.5rem", marginTop: "1rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
          <span style={{ fontSize: "0.82rem", color: "#6b6b80" }}>Results</span>
          <span style={{ fontSize: "0.82rem", fontWeight: 600, color: "#e8603c" }}>
            {filtered.length} of {allLogs.length} {allLogs.length === 1 ? "entry" : "entries"}
          </span>
        </div>

        {filtered.length > 0 && (
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.78rem" }}>
            <thead>
              <tr style={{ background: "#faf5f0", color: "#6b6b80", fontSize: "0.72rem" }}>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Case</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Agent</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Step</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Action</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Time</th>
              </tr>
            </thead>
            <tbody>
              {filtered.slice(0, 30).map((r, i) => (
                <tr key={`${r.run_id}-${i}`} style={{ borderBottom: "1px solid #f0f0f0" }}>
                  <td style={{ padding: "0.5rem 0.75rem", color: "#6b6b80" }}>{r.case_id}</td>
                  <td style={{ padding: "0.5rem 0.75rem" }}>{r.actor || "\u2014"}</td>
                  <td style={{ padding: "0.5rem 0.75rem" }}>
                    <span style={{ fontSize: "0.68rem", padding: "0.125rem 0.375rem", background: "#e2e8f0", color: "#475569", borderRadius: "3px" }}>
                      {r.step || "\u2014"}
                    </span>
                  </td>
                  <td style={{ padding: "0.5rem 0.75rem" }}>
                    <span style={{ fontSize: "0.68rem", padding: "0.125rem 0.375rem" }}>{r.action || "\u2014"}</span>
                  </td>
                  <td style={{ padding: "0.5rem 0.75rem", fontFamily: "monospace", fontSize: "0.72rem", color: "#6b6b80" }}>
                    {formatDate(r.timestamp)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {filtered.length === 0 && !loading && (
          <div style={{ padding: "1rem", textAlign: "center", color: "#6b6b80" }}>
            {allLogs.length === 0
              ? <p>No agent activity yet. Create a ticket via Chat to generate agent logs.</p>
              : <p>No entries match the selected filters.</p>
            }
          </div>
        )}
      </div>
    </div>
  );
}

export default AgentActivityTab;
