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
    <div style={{ padding: "2rem 2.5rem" }}>
      <h2>Search</h2>

      <div style={{ background: "#fff", border: "1px solid var(--border)", borderRadius: 12, padding: "1.5rem", marginBottom: "1.5rem", boxShadow: "0 2px 8px rgba(26,26,46,0.04)" }}>
        <h3 style={{ margin: "0 0 1rem 0", fontSize: "0.88rem", color: "var(--text-secondary)" }}>Search Tickets</h3>

        <div style={{ display: "grid", gap: "0.5rem", gridTemplateColumns: "1fr 1fr" }}>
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

      <div style={{ background: "#fff", border: "1px solid var(--border)", borderRadius: 12, padding: "1.5rem", marginTop: "1rem", boxShadow: "0 2px 8px rgba(26,26,46,0.04)" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
          <span style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>Results</span>
          <span style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--primary)" }}>{resultCount} {resultCount === 1 ? "ticket" : "tickets"}</span>
        </div>

        {resultCount > 0 && (
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.78rem" }}>
            <thead>
              <tr style={{ background: "#faf5f0", color: "var(--text-muted)", fontSize: "0.72rem" }}>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>ID</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Subject</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Employee</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Priority</th>
                <th style={{ padding: "0.5rem 0.75rem", textAlign: "left" }}>Status</th>
              </tr>
            </thead>
            <tbody>
              {tickets.slice(0, 20).map((t) => (
                <tr key={t.case_id} style={{ borderBottom: "1px solid var(--border-light)", transition: "background 150ms" }}>
                  <td style={{ color: "var(--text-muted)" }}>{t.case_id}</td>
                  <td>{t.subject}</td>
                  <td>{t.employee_id || "—"}</td>
                  <td>
                    <span className={`badge badge-${t.priority}`} style={{ fontSize: "0.65rem", padding: "0.125rem 0.375rem" }}>{t.priority}</span>
                  </td>
                  <td>
                    <span className={`badge badge-${t.status}`} style={{ fontSize: "0.65rem", padding: "0.125rem 0.375rem" }}>{t.status}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {resultCount === 0 && !loading && (
          <div style={{ padding: "1rem", textAlign: "center", color: "var(--text-muted)" }}>
            <p>No tickets found matching your search.</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default SearchTab;