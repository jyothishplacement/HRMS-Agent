import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";
import { getTasks } from "../api";

function TaskTab() {
  const { isLoggedIn } = useAuth();
  const [allTasks, setAllTasks] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [ownerFilter, setOwnerFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getTasks();
      setAllTasks(res.tasks || []);
    } catch (err) {
      console.error("Error loading tasks:", err);
      setAllTasks([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { if (isLoggedIn) load(); }, [isLoggedIn, load]);

  const filtered = allTasks.filter((t) => {
    if (statusFilter && t.status !== statusFilter) return false;
    if (ownerFilter && (t.owner || "") !== ownerFilter) return false;
    if (priorityFilter && t.priority !== priorityFilter) return false;
    return true;
  });

  const owners = [...new Set(allTasks.map((t) => t.owner).filter(Boolean))].sort();
  const blocked = allTasks.filter((t) => t.status === "blocked").length;

  const clearFilters = () => { setStatusFilter(""); setOwnerFilter(""); setPriorityFilter(""); };

  return (
    <div className="tab-content">
      <h2>Task View</h2>

      <div className="metrics-row">
        <div className="stat-card">
          <div className="stat-value">{allTasks.length}</div>
          <div className="stat-label">Total Tasks</div>
        </div>
        <div className="stat-card stat-card--pending">
          <div className="stat-value">{blocked}</div>
          <div className="stat-label">Blocked</div>
        </div>
        <div className="stat-card stat-card--closed">
          <div className="stat-value">{filtered.length}</div>
          <div className="stat-label">Matching</div>
        </div>
      </div>

      <div className="tab-filters">
        <div className="form-group">
          <label>Status</label>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All</option>
            <option value="pending">Pending</option>
            <option value="in_progress">In Progress</option>
            <option value="blocked">Blocked</option>
            <option value="completed">Completed</option>
          </select>
        </div>
        <div className="form-group">
          <label>Owner</label>
          <select value={ownerFilter} onChange={(e) => setOwnerFilter(e.target.value)}>
            <option value="">All</option>
            {owners.map((o) => <option key={o} value={o}>{o}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Priority</label>
          <select value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
            <option value="">All</option>
            <option value="urgent">Urgent</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </div>
      </div>

      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem" }}>
        <button className="btn" onClick={clearFilters}>Clear</button>
        <button className="btn btn-primary" onClick={load} disabled={loading}>
          {loading ? "Loading..." : "Refresh"}
        </button>
      </div>

      {loading && <div className="empty-state">Loading tasks...</div>}

      {!loading && filtered.length === 0 && (
        <div className="empty-state"><p>No tasks match the filters.</p></div>
      )}

      {!loading && filtered.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Project</th>
              <th>Owner</th>
              <th>Priority</th>
              <th>Status</th>
              <th>Due</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((t) => (
              <tr key={t.id}>
                <td>{t.name}</td>
                <td style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{t.project_name || "\u2014"}</td>
                <td style={{ fontSize: "0.78rem" }}>{t.owner || "\u2014"}</td>
                <td><span className={`badge badge-${t.priority}`}>{t.priority}</span></td>
                <td><span className={`badge badge-${t.status}`}>{t.status}</span></td>
                <td style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{t.due_date || "\u2014"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default TaskTab;
