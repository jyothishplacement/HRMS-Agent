import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";
import { searchCases, getEmployees } from "../api";

function AssignedTab() {
  const { isLoggedIn } = useAuth();
  const [employees, setEmployees] = useState([]);
  const [allTickets, setAllTickets] = useState([]);
  const [ownerFilter, setOwnerFilter] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [empRes, ticketRes] = await Promise.all([
        getEmployees(),
        searchCases({}),
      ]);
      setEmployees(empRes.employees || []);
      setAllTickets(ticketRes.results || []);
    } catch (err) {
      console.error("Error loading data:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { if (isLoggedIn) load(); }, [isLoggedIn, load]);

  const hrUsers = employees.filter((e) =>
    ["hr_officer", "payroll_officer", "manager", "admin"].includes(e.role)
  );

  const deptEmpIds = deptFilter
    ? new Set(employees.filter((e) => e.department === deptFilter).map((e) => e.id))
    : null;

  const filtered = allTickets.filter((t) => {
    if (ownerFilter && (t.owner || "") !== ownerFilter) return false;
    if (deptEmpIds && !deptEmpIds.has(t.employee_id)) return false;
    if (statusFilter && t.status !== statusFilter) return false;
    return true;
  });

  const unassigned = allTickets.filter((t) => !t.owner && ["open", "pending"].includes(t.status));
  const overdue = allTickets.filter((t) => t.due_date && new Date(t.due_date) < new Date() && !["closed", "approved"].includes(t.status));

  const departments = [...new Set(employees.map((e) => e.department).filter(Boolean))].sort();

  const clearFilters = () => { setOwnerFilter(""); setDeptFilter(""); setStatusFilter(""); };

  const empName = (id) => { const e = employees.find((e) => e.id === id); return e ? e.name : id; };

  return (
    <div className="tab-content">
      <h2>Assigned User View</h2>

      <div className="metrics-row">
        <div className="stat-card">
          <div className="stat-value">{filtered.length}</div>
          <div className="stat-label">Matching</div>
        </div>
        <div className="stat-card stat-card--pending">
          <div className="stat-value">{unassigned.length}</div>
          <div className="stat-label">Unassigned</div>
        </div>
        <div className="stat-card stat-card--urgent">
          <div className="stat-value">{overdue.length}</div>
          <div className="stat-label">Overdue</div>
        </div>
      </div>

      <div className="tab-filters">
        <div className="form-group">
          <label>Assigned To</label>
          <select value={ownerFilter} onChange={(e) => setOwnerFilter(e.target.value)}>
            <option value="">All</option>
            <option value="__unassigned__">Unassigned only</option>
            {hrUsers.map((u) => (
              <option key={u.id} value={u.id}>{u.name} ({u.role.replace(/_/g, " ")})</option>
            ))}
          </select>
        </div>
        <div className="form-group">
          <label>Department</label>
          <select value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)}>
            <option value="">All</option>
            {departments.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Status</label>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All</option>
            <option value="open">Open</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="closed">Closed</option>
          </select>
        </div>
      </div>

      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem" }}>
        <button className="btn" onClick={clearFilters}>Clear</button>
        <button className="btn btn-primary" onClick={load} disabled={loading}>
          {loading ? "Loading..." : "Refresh"}
        </button>
      </div>

      {!loading && filtered.length === 0 && (
        <div className="empty-state"><p>No tickets match the filters.</p></div>
      )}

      {!loading && filtered.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Case ID</th>
              <th>Subject</th>
              <th>Employee</th>
              <th>Assigned To</th>
              <th>Priority</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, 30).map((t) => (
              <tr key={t.case_id}>
                <td style={{ fontFamily: "monospace", fontSize: "0.72rem", color: "var(--text-muted)" }}>{t.case_id}</td>
                <td>{t.subject}</td>
                <td style={{ fontSize: "0.78rem" }}>{empName(t.employee_id)}</td>
                <td style={{ fontSize: "0.78rem" }}>{t.owner ? empName(t.owner) : <span style={{ color: "var(--text-muted)" }}>Unassigned</span>}</td>
                <td><span className={`badge badge-${t.priority}`}>{t.priority}</span></td>
                <td><span className={`badge badge-${t.status}`}>{t.status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default AssignedTab;
