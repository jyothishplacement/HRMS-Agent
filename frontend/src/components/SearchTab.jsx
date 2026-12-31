import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";
import { searchCases } from "../api";
import { exportCSV } from "../api";

function SearchTab() {
  const { employeeId, role, isLoggedIn } = useAuth();
  const [query, setQuery] = useState("");
  const [sortBy, setSortBy] = useState("newest");
  const [tickets, setTickets] = useState([]);
  const [resultCount, setResultCount] = useState(0);
  const [allowanceNote, setAllowanceNote] = useState("");
  const [loading, setLoading] = useState(false);

  const loadTickets = useCallback(async (searchParams) => {
    setLoading(true);
    try {
      const res = await searchCases(searchParams);
      const allResults = res.results || [];
      setTickets(allResults);
      setResultCount(allResults.length);
      setAllowanceNote(
        role
          ? `Showing results you have access to based on your ${role.replace(
              "_",
              " "
            )} role.`
          : ""
      );
    } catch (err) {
      console.error("Error searching tickets:", err);
      setTickets([]);
      setResultCount(0);
      setAllowanceNote(
        "Unable to load results. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  const applySearch = useCallback(() => {
    const params = {
      q: query || "",
      category: "",
      priority: "",
      status: "",
    };
    loadTickets(params);
  }, [query, loadTickets]);

  const clearSearch = useCallback(() => {
    setQuery("");
    const params = { q: "" };
    loadTickets(params);
  }, [loadTickets]);

  useEffect(() => {
    if (isLoggedIn) {
      applySearch();
    }
  }, [isLoggedIn, applySearch]);

  return (
    <div className="tab-content">
      <h2>Search</h2>

      <div className="filter-section">
        <h3 style={{ margin: "0 0 1rem 0", fontSize: "0.88rem", color: "var(--text-secondary)" }}>Search Tickets</h3>

        <div className="form-row">
          <div>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ticket number, employee name, or keyword..."
              style={{
                width: "100%", padding: "0.5rem 0.625rem",
                border: "1px solid var(--border)", borderRadius: 6,
                fontSize: "0.82rem", background: "#fff", color: "var(--text)"
              }}
            />
          </div>
          <div>
            <select
              onChange={(e) => setSortBy(e.target.value)}
              style={{
                width: "100%", padding: "0.5rem 0.625rem",
                border: "1px solid var(--border)", borderRadius: 6,
                fontSize: "0.82rem", background: "#fff", color: "var(--text)"
              }}
            >
              <option value="newest">Newest first</option>
              <option value="oldest">Oldest first</option>
              <option value="priority">Priority (high to low)</option>
              <option value="status">Status</option>
            </select>
          </div>
        </div>

        <div style={{ marginTop: "0.75rem" }}>
          <button
            onClick={applySearch}
            style={{
              padding: "0.5rem 1rem", border: "1px solid var(--primary)", borderRadius: 6,
              background: "var(--primary)", color: "#fff", fontSize: "0.82rem", fontWeight: 600, cursor: "pointer"
            }}
            disabled={loading}
          >
            {loading ? "Searching..." : "Search"}
          </button>
          <button
            onClick={clearSearch}
            style={{
              padding: "0.5rem 1rem", border: "1px solid var(--border)", borderRadius: 6,
              background: "transparent", color: "var(--text)", fontSize: "0.82rem", cursor: "pointer", marginLeft: "0.5rem"
            }}
          >
            Clear
          </button>
        </div>

        {allowanceNote && (
          <div style={{
            background: "#eff6ff", border: "1px solid #bfdbfe",
            borderRadius: 6, padding: "0.5rem 0.75rem", marginTop: "0.5rem",
            fontSize: "0.75rem", color: "var(--info)"
          }}>
            {allowanceNote}
          </div>
        )}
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
                <th>Employee</th>
                <th>Priority</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {tickets.slice(0, 20).map((t) => (
                <tr key={t.case_id}>
                  <td className="text-muted">{t.case_id}</td>
                  <td>{t.subject}</td>
                  <td>{t.employee_id || "—"}</td>
                  <td><span className={`badge badge-${t.priority}`}>{t.priority}</span></td>
                  <td><span className={`badge badge-${t.status}`}>{t.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        )}

        {resultCount === 0 && !loading && (
          <div className="empty-state">
            <p>No tickets found matching your search.</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default SearchTab;