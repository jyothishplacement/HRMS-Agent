import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";
import { searchCases } from "../api";

function toDate(val) {
  if (!val) return null;
  const d = new Date(val);
  return isNaN(d) ? null : d;
}

function DateTab() {
  const { isLoggedIn } = useAuth();
  const [allTickets, setAllTickets] = useState([]);
  const [dateField, setDateField] = useState("created");
  const [rangeType, setRangeType] = useState("last7");
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");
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

  const getRange = () => {
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    if (rangeType === "today") return [today, new Date(today.getTime() + 86400000 - 1)];
    if (rangeType === "last7") return [new Date(today.getTime() - 6 * 86400000), now];
    if (rangeType === "thisMonth") return [new Date(now.getFullYear(), now.getMonth(), 1), now];
    if (rangeType === "lastMonth") {
      const first = new Date(now.getFullYear(), now.getMonth() - 1, 1);
      const last = new Date(now.getFullYear(), now.getMonth(), 0, 23, 59, 59);
      return [first, last];
    }
    if (rangeType === "custom" && customStart && customEnd) {
      return [new Date(customStart), new Date(customEnd + "T23:59:59")];
    }
    return [null, null];
  };

  const [start, end] = getRange();

  const filtered = allTickets.filter((t) => {
    if (!start || !end) return true;
    let val = null;
    if (dateField === "created") val = toDate(t.created_at);
    else if (dateField === "due") val = toDate(t.due_date);
    else if (dateField === "closed") val = toDate(t.closed_at);
    else if (dateField === "updated") val = toDate(t.updated_at);
    if (!val) return false;
    return val >= start && val <= end;
  });

  const clearFilters = () => { setDateField("created"); setRangeType("last7"); setCustomStart(""); setCustomEnd(""); };

  const rangeLabel = start && end
    ? `${start.toLocaleDateString()} - ${end.toLocaleDateString()}`
    : "All dates";

  return (
    <div className="tab-content">
      <h2>Date Filter</h2>

      <div className="tab-filters">
        <div className="form-group">
          <label>Date Field</label>
          <select value={dateField} onChange={(e) => setDateField(e.target.value)}>
            <option value="created">Created</option>
            <option value="due">Due</option>
            <option value="closed">Closed</option>
            <option value="updated">Updated</option>
          </select>
        </div>
        <div className="form-group">
          <label>Range</label>
          <select value={rangeType} onChange={(e) => setRangeType(e.target.value)}>
            <option value="today">Today</option>
            <option value="last7">Last 7 days</option>
            <option value="thisMonth">This month</option>
            <option value="lastMonth">Last month</option>
            <option value="custom">Custom range</option>
          </select>
        </div>
        {rangeType === "custom" && (
          <>
            <div className="form-group">
              <label>Start</label>
              <input type="date" value={customStart} onChange={(e) => setCustomStart(e.target.value)} />
            </div>
            <div className="form-group">
              <label>End</label>
              <input type="date" value={customEnd} onChange={(e) => setCustomEnd(e.target.value)} />
            </div>
          </>
        )}
      </div>

      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem", alignItems: "center" }}>
        <button className="btn" onClick={clearFilters}>Clear</button>
        <button className="btn btn-primary" onClick={load} disabled={loading}>{loading ? "Loading..." : "Refresh"}</button>
        <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
          {rangeLabel} &mdash; {filtered.length} of {allTickets.length} tickets
        </span>
      </div>

      {!loading && filtered.length === 0 && (
        <div className="empty-state"><p>No tickets found in this date range.</p></div>
      )}

      {!loading && filtered.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Case ID</th><th>Subject</th><th>Category</th><th>Priority</th><th>Status</th><th>Created</th><th>Due</th>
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
                <td style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{t.created_at ? new Date(t.created_at).toLocaleDateString() : "\u2014"}</td>
                <td style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{t.due_date ? new Date(t.due_date).toLocaleDateString() : "\u2014"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default DateTab;
