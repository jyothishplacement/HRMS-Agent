import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";
import { searchCases } from "../api";

const CATEGORIES = ["", "salary", "leave", "policy", "policy_question", "joining", "leaving", "access", "workplace_concern"];
const PRIORITIES = ["", "urgent", "high", "medium", "low"];
const STATUSES = ["", "open", "pending", "approved", "closed"];

function StatusTab() {
  const { isLoggedIn } = useAuth();
  const [allTickets, setAllTickets] = useState([]);
  const [category, setCategory] = useState("");
  const [priority, setPriority] = useState("");
  const [status, setStatus] = useState("");
  const [overdueOnly, setOverdueOnly] = useState(false);
  const [approvalOnly, setApprovalOnly] = useState(false);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await searchCases({});
      setAllTickets(res.results || []);
    } catch { setAllTickets([]); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { if (isLoggedIn) load(); }, [isLoggedIn, load]);

  const now = new Date();
  const filtered = allTickets.filter((t) => {
    if (category && t.category !== category) return false;
    if (priority && t.priority !== priority) return false;
    if (status && t.status !== status) return false;
    if (overdueOnly) {
      if (!t.due_date || new Date(t.due_date) >= now || t.status === "closed") return false;
    }
    if (approvalOnly && t.status !== "pending") return false;
    return true;
  });

  const clearFilters = () => { setCategory(""); setPriority(""); setStatus(""); setOverdueOnly(false); setApprovalOnly(false); };

  return (
    <div className="tab-content">
      <h2>Status & Priority</h2>

      <div className="metrics-row">
        <div className="stat-card">
          <div className="stat-value">{filtered.length}</div>
          <div className="stat-label">Matching</div>
        </div>
        <div className="stat-card stat-card--urgent">
          <div className="stat-value">{allTickets.filter((t) => t.due_date && new Date(t.due_date) < now && t.status !== "closed").length}</div>
          <div className="stat-label">Overdue</div>
        </div>
        <div className="stat-card stat-card--pending">
          <div className="stat-value">{allTickets.filter((t) => t.status === "pending").length}</div>
          <div className="stat-label">Pending Approval</div>
        </div>
      </div>

      <div className="tab-filters">
        <div className="form-group">
          <label>Category</label>
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All</option>
            {CATEGORIES.filter(Boolean).map((c) => <option key={c} value={c}>{c.replace(/_/g, " ")}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Priority</label>
          <select value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option value="">All</option>
            {PRIORITIES.filter(Boolean).map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Status</label>
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All</option>
            {STATUSES.filter(Boolean).map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
      </div>

      <div style={{ display: "flex", gap: "1rem", marginBottom: "1rem", alignItems: "center" }}>
        <label style={{ display: "flex", alignItems: "center", gap: 4, fontSize: "0.82rem", cursor: "pointer" }}>
          <input type="checkbox" checked={overdueOnly} onChange={(e) => setOverdueOnly(e.target.checked)} /> Overdue only
        </label>
        <label style={{ display: "flex", alignItems: "center", gap: 4, fontSize: "0.82rem", cursor: "pointer" }}>
          <input type="checkbox" checked={approvalOnly} onChange={(e) => setApprovalOnly(e.target.checked)} /> Waiting for approval
        </label>
        <button className="btn" onClick={clearFilters}>Clear</button>
        <button className="btn btn-primary" onClick={load} disabled={loading}>{loading ? "Loading..." : "Refresh"}</button>
      </div>

      {!loading && filtered.length === 0 && (
        <div className="empty-state"><p>No tickets match the filters.</p></div>
      )}

      {!loading && filtered.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Case ID</th><th>Subject</th><th>Category</th><th>Priority</th><th>Status</th><th>Due</th>
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, 30).map((t) => (
              <tr key={t.case_id}>
                <td style={{ fontFamily: "monospace", fontSize: "0.72rem", color: "var(--text-muted)" }}>{t.case_id}</td>
                <td>{t.subject}</td>
                <td>{(t.category || "").replace(/_/g, " ")}</td>
                <td><span className={`badge badge-${t.priority}`}>{t.priority}</span></td>
                <td><span className={`badge badge-${t.status}`}>{t.status}</span></td>
                <td style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{t.due_date ? new Date(t.due_date).toLocaleDateString() : "\u2014"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default StatusTab;
