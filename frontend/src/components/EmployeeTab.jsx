import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";
import { getEmployees, searchCases } from "../api";

function EmployeeTab() {
  const { isLoggedIn } = useAuth();
  const [employees, setEmployees] = useState([]);
  const [tickets, setTickets] = useState([]);
  const [filters, setFilters] = useState({ name: "", department: "", country: "", role: "" });
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [empRes, ticketRes] = await Promise.all([
        getEmployees(),
        searchCases({}),
      ]);
      setEmployees(empRes.employees || []);
      setTickets(ticketRes.results || []);
    } catch (err) {
      console.error("Error loading employees:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { if (isLoggedIn) load(); }, [isLoggedIn, load]);

  const filtered = employees.filter((e) => {
    if (filters.name && !e.name.toLowerCase().includes(filters.name.toLowerCase()) && !e.id.toLowerCase().includes(filters.name.toLowerCase())) return false;
    if (filters.department && e.department !== filters.department) return false;
    if (filters.country && e.country !== filters.country) return false;
    if (filters.role && e.role !== filters.role) return false;
    return true;
  });

  const departments = [...new Set(employees.map((e) => e.department).filter(Boolean))].sort();
  const countries = [...new Set(employees.map((e) => e.country).filter(Boolean))].sort();
  const roles = [...new Set(employees.map((e) => e.role).filter(Boolean))].sort();

  const ticketCountFor = (empId) => tickets.filter((t) => t.employee_id === empId).length;
  const openCountFor = (empId) => tickets.filter((t) => t.employee_id === empId && ["open", "pending"].includes(t.status)).length;

  const clearFilters = () => setFilters({ name: "", department: "", country: "", role: "" });

  return (
    <div className="tab-content">
      <h2>Employee Directory</h2>

      <div className="tab-filters">
        <div className="form-group">
          <label>Name / ID</label>
          <input
            type="text"
            value={filters.name}
            onChange={(e) => setFilters((f) => ({ ...f, name: e.target.value }))}
            placeholder="Search by name or ID..."
          />
        </div>
        <div className="form-group">
          <label>Department</label>
          <select value={filters.department} onChange={(e) => setFilters((f) => ({ ...f, department: e.target.value }))}>
            <option value="">All</option>
            {departments.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Country</label>
          <select value={filters.country} onChange={(e) => setFilters((f) => ({ ...f, country: e.target.value }))}>
            <option value="">All</option>
            {countries.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Role</label>
          <select value={filters.role} onChange={(e) => setFilters((f) => ({ ...f, role: e.target.value }))}>
            <option value="">All</option>
            {roles.map((r) => <option key={r} value={r}>{r.replace(/_/g, " ")}</option>)}
          </select>
        </div>
      </div>

      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem" }}>
        <button className="btn" onClick={clearFilters}>Clear</button>
        <span style={{ fontSize: "0.82rem", color: "var(--text-muted)", alignSelf: "center" }}>
          {filtered.length} of {employees.length} employees
        </span>
      </div>

      {loading && <div className="empty-state">Loading employees...</div>}

      {!loading && filtered.length === 0 && (
        <div className="empty-state">
          <p>No employees match the filters.</p>
        </div>
      )}

      {!loading && filtered.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>Department</th>
              <th>Country</th>
              <th>Role</th>
              <th>Manager</th>
              <th>Tickets</th>
              <th>Open</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((e) => (
              <tr key={e.id}>
                <td style={{ fontFamily: "monospace", fontSize: "0.78rem" }}>{e.id}</td>
                <td>{e.name}</td>
                <td>{e.department}</td>
                <td>{e.country}</td>
                <td><span className="badge">{e.role.replace(/_/g, " ")}</span></td>
                <td style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{e.manager_id || "\u2014"}</td>
                <td>{ticketCountFor(e.id)}</td>
                <td>{openCountFor(e.id) > 0 ? <span className="badge badge-pending">{openCountFor(e.id)}</span> : "0"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default EmployeeTab;
