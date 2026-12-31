import { useState, useEffect, useCallback } from "react";
import { getAuditLogs, getCacheStats, getNotifications, getAlerts } from "../api";
import { useAuth } from "../context/AuthContext";
import FilterToolbar from "./FilterToolbar";

function formatDate(iso) {
  if (!iso) return "\u2014";
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  return d.toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Kolkata", hour12: true });
}

function BarChart({ data, maxVal }) {
  const max = maxVal || Math.max(...Object.values(data), 1);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 4, marginTop: 8 }}>
      {Object.entries(data).map(([label, val]) => (
        <div key={label} style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ fontSize: "0.72rem", color: "var(--text-muted)", minWidth: 120, textAlign: "right" }}>{label}</span>
          <div style={{ flex: 1, height: 18, background: "var(--border-light)", borderRadius: 4, overflow: "hidden" }}>
            <div style={{ width: `${Math.max((val / max) * 100, 2)}%`, height: "100%", background: "var(--primary)", borderRadius: 4, display: "flex", alignItems: "center", justifyContent: "flex-end", paddingRight: 6, fontSize: "0.6rem", fontWeight: 600, color: "#fff" }}>
              {val}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

export default function TelemetryTab() {
  const { role, employeeId } = useAuth();
  const [logs, setLogs] = useState([]);
  const [cache, setCache] = useState({});
  const [notifs, setNotifs] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [logRes, cacheRes, notifRes] = await Promise.all([
        getAuditLogs(500),
        getCacheStats(),
        getNotifications(employeeId || ""),
      ]);
      setLogs(logRes.logs || []);
      setCache(cacheRes || {});
      setNotifs(notifRes.notifications || []);
    } catch {}

    try {
      const alertRes = await getAlerts(true);
      setAlerts(alertRes.alerts || []);
    } catch {}

    setLoading(false);
  }, [employeeId]);

  useEffect(() => { load(); }, [load]);

  if (!["admin", "hr_officer"].includes(role)) {
    return (
      <div className="tab-content">
        <h2>Telemetry &amp; Observability</h2>
        <div className="empty-state">
          <div className="empty-state-icon">&#128274;</div>
          <p>Access restricted</p>
          <p className="text-muted">Telemetry dashboard requires admin or HR officer role. You are logged in as <strong>{role}</strong>.</p>
        </div>
      </div>
    );
  }

  const agentCounts = {};
  const llmCalls = [];
  const errors = [];
  const hookLogs = [];
  for (const l of logs) {
    agentCounts[l.actor] = (agentCounts[l.actor] || 0) + 1;
    if (l.action === "llm_call" && l.details) {
      try { llmCalls.push(JSON.parse(l.details)); } catch {}
    }
    if ((l.action || "").toLowerCase().includes("error") || (l.action || "").toLowerCase().includes("failed")) {
      errors.push(l);
    }
    if (l.step === "PreToolUse" || l.step === "PostToolUse") {
      hookLogs.push(l);
    }
  }

  const totalTokens = llmCalls.reduce((s, c) => s + (c.input_tokens || 0) + (c.output_tokens || 0), 0);
  const totalCost = llmCalls.reduce((s, c) => s + (c.cost || 0), 0);
  const avgLatency = llmCalls.length > 0 ? llmCalls.reduce((s, c) => s + (c.latency_ms || 0), 0) / llmCalls.length : 0;
  const blockedByHooks = hookLogs.filter((l) => (l.action || "").includes("block")).length;

  const byModel = {};
  for (const c of llmCalls) {
    const m = c.model || "unknown";
    if (!byModel[m]) byModel[m] = { calls: 0, tokens: 0, cost: 0 };
    byModel[m].calls += 1;
    byModel[m].tokens += (c.input_tokens || 0) + (c.output_tokens || 0);
    byModel[m].cost += c.cost || 0;
  }

  const exportData = logs.map((l) => ({
    case_id: l.case_id, run_id: l.run_id, step: l.step,
    actor: l.actor, action: l.action, details: (l.details || "").slice(0, 300), timestamp: l.timestamp,
  }));

  return (
    <div className="tab-content">
      <h2>Telemetry &amp; Observability</h2>

      {loading && <div className="empty-state">Loading telemetry data...</div>}

      {!loading && (
        <>
          {/* Section 1: Agent Activity */}
          <h3>Agent Activity</h3>
          <div className="metrics-row">
            <div className="stat-card">
              <div className="stat-value">{logs.length}</div>
              <div className="stat-label">Log Entries</div>
            </div>
            <div className="stat-card stat-card--open">
              <div className="stat-value">{llmCalls.length}</div>
              <div className="stat-label">LLM Calls</div>
            </div>
            <div className="stat-card stat-card--urgent">
              <div className="stat-value">{errors.length}</div>
              <div className="stat-label">Errors</div>
            </div>
            <div className="stat-card stat-card--closed">
              <div className="stat-value">{Object.keys(agentCounts).length}</div>
              <div className="stat-label">Unique Agents</div>
            </div>
          </div>

          <div className="filter-section" style={{ marginBottom: "1rem" }}>
            <h3 style={{ marginBottom: 2 }}>Calls by Agent</h3>
            <BarChart data={agentCounts} />
          </div>

          {/* Section 2: Token & Cost */}
          <h3>Token &amp; Cost Metrics</h3>
          <div className="metrics-row">
            <div className="stat-card">
              <div className="stat-value">{totalTokens.toLocaleString()}</div>
              <div className="stat-label">Total Tokens</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">${totalCost.toFixed(4)}</div>
              <div className="stat-label">Total Cost</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">{Math.round(avgLatency)}ms</div>
              <div className="stat-label">Avg Latency</div>
            </div>
          </div>

          {Object.keys(byModel).length > 0 && (
          <div className="filter-section" style={{ marginBottom: "1rem" }}>
              <h3 style={{ marginBottom: 2 }}>By Model</h3>
              {Object.entries(byModel).map(([m, d]) => (
                <div key={m} style={{ fontSize: "0.82rem", marginBottom: 2, color: "var(--text-secondary)" }}>
                  <strong>{m}</strong>: {d.calls} calls, {d.tokens.toLocaleString()} tokens, ${d.cost.toFixed(4)}
                </div>
              ))}
            </div>
          )}

          {/* Section 3: Cache Performance */}
          <h3>Cache Performance (CS9)</h3>
          <div className="metrics-row">
            <div className="stat-card">
              <div className="stat-value">{cache.hit_rate_pct ?? 0}%</div>
              <div className="stat-label">Hit Rate</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">{cache.hits ?? 0} / {cache.misses ?? 0}</div>
              <div className="stat-label">Hits / Misses</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">{cache.active_entries ?? 0}</div>
              <div className="stat-label">Active Entries</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">{cache.blocked_sensitive ?? 0}</div>
              <div className="stat-label">Blocked (Sensitive)</div>
            </div>
          </div>

          {/* Section 4: Hook Activity */}
          <h3>Hook Activity (CS13 / CS14)</h3>
          <div className="metrics-row">
            <div className="stat-card">
              <div className="stat-value">{hookLogs.length}</div>
              <div className="stat-label">Hook Checks</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">{blockedByHooks}</div>
              <div className="stat-label">Blocked by Hooks</div>
            </div>
          </div>

          {/* Section 5: Alerts */}
          {alerts.length > 0 && (
            <>
              <h3>Active Alerts (OB6)</h3>
              {alerts.map((a) => (
                <div key={a.id} className={`alert alert-${a.severity === "critical" ? "error" : "warning"}`} style={{ marginBottom: 4 }}>
                  <strong>[{a.severity}]</strong> {a.message} <span className="text-muted" style={{ fontSize: "0.72rem" }}>({a.case_id}, {formatDate(a.created_at)})</span>
                </div>
              ))}
            </>
          )}

          {/* Section 6: Recent Errors */}
          {errors.length > 0 && (
            <>
              <h3>Recent Errors</h3>
              {errors.slice(0, 10).map((e, i) => (
                <div key={i} className="alert alert-error" style={{ marginBottom: 4, fontSize: "0.82rem" }}>
                  <strong>{e.case_id}</strong> | {e.actor}: {e.action} &mdash; {(e.details || "").slice(0, 150)}
                </div>
              ))}
            </>
          )}

          {/* Section 7: Notifications */}
          <h3>Notifications (TM5)</h3>
          {notifs.length === 0 ? (
            <p className="text-muted" style={{ fontSize: "0.82rem" }}>No notifications</p>
          ) : (
            <div style={{ maxHeight: 200, overflowY: "auto" }}>
              {notifs.slice(-15).reverse().map((n, i) => (
                <div key={i} style={{ fontSize: "0.78rem", marginBottom: 2, color: "var(--text-secondary)" }}>
                  <span style={{ fontWeight: n.read ? 400 : 600 }}>{n.read ? "" : "NEW "}</span>
                  [{n.event_type}] {n.message?.slice(0, 100)} <span className="text-muted">({formatDate(n.created_at)})</span>
                </div>
              ))}
            </div>
          )}

          {/* Export */}
          <div style={{ marginTop: "1rem" }}>
            <FilterToolbar
              count={logs.length}
              label="audit log entries"
              exportData={exportData}
              exportFilename="telemetry_audit_logs.csv"
            />
          </div>
        </>
      )}
    </div>
  );
}