"""Agent 10 — Analytics: analyzes ticket workload, delays, risks (aggregated only)."""
from datetime import datetime, timezone
from sqlalchemy import func
from src.database import AuditLog
from src.DatabaseModels import Ticket

AGENT_NAME = "AnalyticsAgent"


def run(case_id: str, run_id: str, db):
    # Aggregates ticket statistics by status, category, priority, and calculates avg resolution time
    by_status = dict(db.query(Ticket.status, func.count(Ticket.id))
                     .group_by(Ticket.status).all())

    by_category = dict(db.query(Ticket.category, func.count(Ticket.id))
                       .group_by(Ticket.category).all())

    by_priority = dict(db.query(Ticket.priority, func.count(Ticket.id))
                       .group_by(Ticket.priority).all())

    total = db.query(func.count(Ticket.id)).scalar() or 0

    closed = db.query(Ticket).filter(
        Ticket.status == "closed", Ticket.closed_at.isnot(None)).all()
    if closed:
        durations = []
        for t in closed:
            if t.created_at and t.closed_at:
                delta = (t.closed_at - t.created_at).total_seconds() / 3600
                durations.append(delta)
        avg_hours = sum(durations) / len(durations) if durations else 0
    else:
        avg_hours = 0

    overdue = db.query(func.count(Ticket.id)).filter(
        Ticket.status == "open",
        Ticket.due_date.isnot(None),
        Ticket.due_date < datetime.now(timezone.utc)
    ).scalar() or 0

    _log(db, case_id, run_id, "analytics_run", f"total={total} overdue={overdue}")

    return {
        "agent": AGENT_NAME,
        "case_id": case_id,
        "status": "completed",
        "result": {
            "total_tickets": total,
            "by_status": by_status,
            "by_category": by_category,
            "by_priority": by_priority,
            "overdue_count": overdue,
            "avg_resolution_hours": round(avg_hours, 2),
            "closed_count": len(closed),
        },
        "error": None,
    }


def _log(db, case_id, run_id, action, details):
    # Writes an audit log entry for the Analytics Agent
    db.add(AuditLog(case_id=case_id, run_id=run_id, step=AGENT_NAME,
                     actor="agent", action=action, details=details,
                     timestamp=datetime.now(timezone.utc)))
    db.commit()
