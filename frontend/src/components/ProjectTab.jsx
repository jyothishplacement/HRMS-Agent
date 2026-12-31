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
    <div style={{ padding: "2rem 2.5rem" }}>
      <h2>Project View</h2>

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
          onClick={applyFilters}
          style={{
            padding: "0.5rem 1rem", border: "1px solid #e8603c", borderRadius: 6,
            background: "#e8603c", color: "#fff", fontSize: "0.82rem", fontWeight: 600, cursor: "pointer"
          }}
          disabled={loading}
        >
          {loading ? "Loading..." : "Search"}
        </button>
      </div>

      <div style={{ background: "#faf5f0", border: "1px solid #ebe3da", borderRadius: 12, padding: "1.5rem", marginBottom: "1.5rem" }}>
        <h3 style={{ margin: "0 0 1rem 0", fontSize: "0.88rem", color: "#3d3d56" }}>Filter by Project</h3>

        <div style={{ display: "grid", gap: "0.5rem", gridTemplateColumns: "1fr 1fr 1fr" }}>
          <div>
            <select
              value={filters.project}
              onChange={(e) => setFilters((f) => ({ ...f, project: e.target.value }))}
              style={{ width: "100%", padding: "0.5rem 0.625rem", border: "1px solid #ebe3da", borderRadius: 6, fontSize: "0.82rem", background: "#fff", color: "#1a1a2e" }}
            >
              <option value="">All projects</option>
              {projects.map((p) => (
                <option key={p.project_id} value={p.project_id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <select
              value={filters.milestone}
              onChange={(e) => setFilters((f) => ({ ...f, milestone: e.target.value }))}
              style={{ width: "100%", padding: "0.5rem 0.625rem", border: "1px solid #ebe3da", borderRadius: 6, fontSize: "0.82rem", background: "#fff", color: "#1a1a2e" }}
            >
              <option value="">All milestones</option>
              <option value="design">Design</option>
              <option value="development">Development</option>
              <option value="testing">Testing</option>
              <option value="deployment">Deployment</option>
            </select>
          </div>
          <div>
            <select
              value={filters.projectOwner}
              onChange={(e) => setFilters((f) => ({ ...f, projectOwner: e.target.value }))}
              style={{ width: "100%", padding: "0.5rem 0.625rem", border: "1px solid #ebe3da", borderRadius: 6, fontSize: "0.82rem", background: "#fff", color: "#1a1a2e" }}
            >
              <option value="">All owners</option>
              {role === "admin" && projects.map((p) => (
                <option key={p.id} value={p.owner}>
                  {p.owner}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div style={{ marginTop: "0.5rem" }}>
          <select
            value={filters.projectStatus}
            onChange={(e) => setFilters((f) => ({ ...f, projectStatus: e.target.value }))}
            style={{ width: "100%", padding: "0.5rem 0.625rem", border: "1px solid #ebe3da", borderRadius: 6, fontSize: "0.82rem", background: "#fff", color: "#1a1a2e" }}
          >
            <option value="">All statuses</option>
            <option value="active">Active</option>
            <option value="completed">Completed</option>
            <option value="on_hold">On Hold</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </div>
      </div>

      <div style={{ background: "#faf5f0", border: "1px solid #ebe3da", borderRadius: 12, padding: "1.5rem", marginTop: "1rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
          <span style={{ fontSize: "0.82rem", color: "#6b6b80" }}>Results</span>
          <span style={{ fontSize: "0.82rem", fontWeight: 600, color: "#e8603c" }}>{resultCount} {resultCount === 1 ? "ticket" : "tickets"}</span>
        </div>

        {resultCount > 0 && (
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.78rem" }}>
            <thead>
              <tr style={{ background: "#faf5f0", color: "#6b6b80", fontSize: "0.72rem" }}>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>ID</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Subject</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Project</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Milestone</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Status</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Priority</th>
              </tr>
            </thead>
            <tbody>
              {tickets.slice(0, 20).map((t) => (
                <tr key={t.case_id} style={{ borderBottom: "1px solid #f0f0f0", transition: "background 150ms" }}>
                  <td style={{ color: "#6b6b80" }}>{t.case_id}</td>
                  <td>{t.subject}</td>
                  <td>{t.project_name || "-"}</td>
                  <td>{t.milestone || "-"}</td>
                  <td>
                    <span className={`badge badge-${t.status}`} style={{ fontSize: "0.65rem", padding: "0.125rem 0.375rem", background: "#f0f0f0", color: "#e8603c" }}>{t.status}</span>
                  </td>
                  <td>
                    <span className={`badge badge-${t.priority}`} style={{ fontSize: "0.65rem", padding: "0.125rem 0.375rem", background: "#f0f0f0", color: "#e8603c" }}>{t.priority}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {resultCount === 0 && !loading && (
          <div style={{ padding: "1rem", textAlign: "center", color: "#6b6b80" }}>
            <p>No tickets found for the selected project.</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default ProjectTab;