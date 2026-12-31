import { exportCSV } from "../api";

export default function FilterToolbar({ count, total, onClear, onExport, exportData, exportFilename, label, onSaveView, viewName }) {
  return (
    <div className="filter-toolbar">
      <div className="filter-toolbar-left">
        <span className="filter-result-count">
          {count !== undefined && (
            <>
              <strong>{count}</strong>
              {total !== undefined && total !== count ? ` of ${total}` : ""} {label || "results"}
            </>
          )}
        </span>
      </div>
      <div className="filter-toolbar-right">
        {onClear && (
          <button className="btn btn-sm btn-ghost" onClick={onClear}>
            Clear Filters
          </button>
        )}
        {exportData && exportData.length > 0 && (
          <button
            className="btn btn-sm"
            onClick={() => exportCSV(exportData, exportFilename || "export.csv")}
          >
            Export CSV
          </button>
        )}
        {onSaveView && viewName && (
          <button
            className="btn btn-sm btn-ghost"
            title="Save this view"
            onClick={() => onSaveView(viewName)}
          >
            💾
          </button>
        )}
      </div>
    </div>
  );
}

export function SLAIndicator({ dueDate, status }) {
  if (!dueDate || status === "closed" || status === "approved") return null;
  const now = new Date();
  const due = new Date(dueDate);
  if (isNaN(due)) return null;

  const hoursLeft = (due - now) / (1000 * 60 * 60);
  const daysLeft = Math.floor(hoursLeft / 24);
  const hrsLeft = Math.floor(hoursLeft % 24);

  if (hoursLeft < 0) {
    const overdue = Math.abs(Math.floor(hoursLeft / 24));
    return <span className="sla-badge sla-overdue">Overdue by {overdue}d</span>;
  }
  if (hoursLeft < 24) {
    return <span className="sla-badge sla-warning">Due in {Math.floor(hoursLeft)}h</span>;
  }
  if (daysLeft <= 2) {
    return <span className="sla-badge sla-caution">Due in {daysLeft}d {hrsLeft}h</span>;
  }
  return <span className="sla-badge sla-ok">{daysLeft}d remaining</span>;
}

export function EmptyState({ icon, title, subtitle }) {
  return (
    <div className="empty-state">
      {icon && <div className="empty-state-icon">{icon}</div>}
      <p>{title || "No results found"}</p>
      {subtitle && <p className="text-muted">{subtitle}</p>}
    </div>
  );
}

export function StatusBadge({ status }) {
  const colors = {
    open: "badge-open",
    pending: "badge-pending",
    approved: "badge-approved",
    closed: "badge-closed",
    reopened: "badge-open",
  };
  return <span className={`badge ${colors[status] || ""}`}>{status}</span>;
}

export function PriorityBadge({ priority }) {
  return <span className={`badge badge-${priority}`}>{priority}</span>;
}