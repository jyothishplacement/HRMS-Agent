import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";
import { searchCases, getProjects } from "../api";
import { exportCSV } from "../api";

function ProjectTab() {
  const { employeeId, role, isLoggedIn } = useAuth();
  const [filters, setFilters] = useState({
    project: "",
    milestone: "",
    projectOwner: "",
    projectStatus: "",
  });
  const [tickets, setTickets] = useState([]);
  const [projects, setProjects] = useState([]);
  const [resultCount, setResultCount] = useState(0);
  const [loading, setLoading] = useState(false);

  const loadProjects = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getProjects();
      setProjects(res.projects || []);
    } catch (err) {
      console.error("Error loading projects:", err);
      setProjects([]);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadTickets = useCallback(async (filtersParams) => {
    setLoading(true);
    try {
      const res = await searchCases(filtersParams);
      const allResults = res.results || [];
      setTickets(allResults);
      setResultCount(allResults.length);
    } catch (err) {
      console.error("Error loading tickets:", err);
      setTickets([]);
      setResultCount(0);
    } finally {
      setLoading(false);
    }
  }, []);

  const applyFilters = useCallback(() => {
    const params = {
      q: "",
      category: filters.project,
      priority: filters.milestone,
      status: filters.projectStatus,
      employee: filters.projectOwner,
    };
    loadTickets(params);
  }, [loadTickets, filters]);

  const clearFilters = useCallback(() => {
    setFilters({
      project: "",
      milestone: "",
      projectOwner: "",
      projectStatus: "",
    });
    const params = { q: "" };
    loadTickets(params);
  }, [loadTickets]);

  useEffect(() => {
    if (isLoggedIn) {
      loadProjects().then(applyFilters);
    }
  }, [isLoggedIn, loadProjects, applyFilters]);

  return (
    <div className="tab-content">
      <h2>Project View</h2>

      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
        <button className="btn" onClick={clearFilters}>Clear</button>
        <button className="btn btn-primary" onClick={applyFilters} disabled={loading}>
          {loading ? "Loading..." : "Search"}
        </button>
      </div>

      <div className="filter-section">
        <h3 style={{ margin: "0 0 1rem 0", fontSize: "0.88rem", color: "var(--text-secondary)" }}>Filter by Project</h3>

        <div className="form-row" style={{ gridTemplateColumns: "1fr 1fr 1fr" }}>
          <div className="form-group">
            <label>Project</label>
            <select
              value={filters.project}
              onChange={(e) => setFilters((f) => ({ ...f, project: e.target.value }))}
            >
              <option value="">All projects</option>
              {projects.map((p) => (
                <option key={p.project_id} value={p.project_id}>{p.name}</option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label>Milestone</label>
            <select
              value={filters.milestone}
              onChange={(e) => setFilters((f) => ({ ...f, milestone: e.target.value }))}
            >
              <option value="">All milestones</option>
              <option value="design">Design</option>
              <option value="development">Development</option>
              <option value="testing">Testing</option>
              <option value="deployment">Deployment</option>
            </select>
          </div>
          <div className="form-group">
            <label>Owner</label>
            <select
              value={filters.projectOwner}
              onChange={(e) => setFilters((f) => ({ ...f, projectOwner: e.target.value }))}
            >
              <option value="">All owners</option>
              {role === "admin" && projects.map((p) => (
                <option key={p.id} value={p.owner}>{p.owner}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="form-group" style={{ marginTop: "0.5rem" }}>
          <label>Status</label>
          <select
            value={filters.projectStatus}
            onChange={(e) => setFilters((f) => ({ ...f, projectStatus: e.target.value }))}
          >
            <option value="">All statuses</option>
            <option value="active">Active</option>
            <option value="completed">Completed</option>
            <option value="on_hold">On Hold</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </div>
      </div>

      <div className="filter-section" style={{ marginTop: "1rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
          <span className="text-muted text-sm">Results</span>
          <span style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--primary)" }}>{resultCount} {resultCount === 1 ? "ticket" : "tickets"}</span>
        </div>

        {resultCount > 0 && (
          <div className="data-table-wrapper">
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Subject</th>
                <th>Project</th>
                <th>Milestone</th>
                <th>Status</th>
                <th>Priority</th>
              </tr>
            </thead>
            <tbody>
              {tickets.slice(0, 20).map((t) => (
                <tr key={t.case_id}>
                  <td className="text-muted">{t.case_id}</td>
                  <td>{t.subject}</td>
                  <td>{t.project_name || "-"}</td>
                  <td>{t.milestone || "-"}</td>
                  <td><span className={`badge badge-${t.status}`}>{t.status}</span></td>
                  <td><span className={`badge badge-${t.priority}`}>{t.priority}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        )}

        {resultCount === 0 && !loading && (
          <div className="empty-state">
            <p>No tickets found for the selected project.</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default ProjectTab;
