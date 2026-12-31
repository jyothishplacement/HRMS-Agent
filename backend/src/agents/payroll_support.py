"""Agent 7 — Payroll Support: investigates salary/payroll issues (own data only)."""
from datetime import datetime, timezone
from src.database import AuditLog
from src.DatabaseModels import Ticket, PayrollRecord

AGENT_NAME = "PayrollSupportAgent"


def run(case_id: str, run_id: str, db, requesting_employee_id: str = None):
    # Looks up payroll data for the ticket's employee, enforcing own-data-only access control
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "failed",
                "result": {}, "error": "Ticket not found"}

    target_id = ticket.employee_id
    caller_id = requesting_employee_id or target_id

    if caller_id != target_id:
        _log(db, case_id, run_id, "access_denied",
             f"Employee {caller_id} attempted to access payroll for {target_id}")
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "access_denied",
                "result": {"reason": "Employees can only access their own payroll data"},
                "error": "Cross-employee data access blocked"}

    if ticket.category == "salary" and ticket.priority in ("high", "urgent"):
        _log(db, case_id, run_id, "salary_change_request",
             "Salary change requests require human approval")
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "needs_approval",
                "result": {"reason": "Salary change requests require human approval"},
                "error": None}

    record = db.query(PayrollRecord).filter(
        PayrollRecord.employee_id == target_id).first()
    if not record:
        _log(db, case_id, run_id, "payroll_lookup", f"No payroll record for {target_id}")
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "failed",
                "result": {}, "error": f"No payroll record for employee {target_id}"}

    _log(db, case_id, run_id, "payroll_lookup",
         f"Retrieved payroll for {target_id}: {record.currency}")

    return {
        "agent": AGENT_NAME,
        "case_id": case_id,
        "status": "completed",
        "result": {
            "employee_id": target_id,
            "salary": record.salary,
            "currency": record.currency,
            "payment_date": record.payment_date,
        },
        "error": None,
    }


def _log(db, case_id, run_id, action, details):
    # Writes an audit log entry for the Payroll Support Agent
    db.add(AuditLog(case_id=case_id, run_id=run_id, step=AGENT_NAME,
                     actor="agent", action=action, details=details,
                     timestamp=datetime.now(timezone.utc)))
    db.commit()
