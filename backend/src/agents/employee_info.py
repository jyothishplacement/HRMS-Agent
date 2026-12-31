"""Agent 5 — Employee Information: identifies missing employee data."""
from datetime import datetime, timezone
from src.database import AuditLog
from src.DatabaseModels import Ticket, Employee

AGENT_NAME = "EmployeeInformationAgent"
REQUIRED_FIELDS = ["name", "department", "manager_id", "country", "role", "joining_date"]


def run(case_id: str, run_id: str, db):
    # Checks the employee record for required fields and reports which are complete vs missing
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "failed",
                "result": {}, "error": "Ticket not found"}

    employee = db.query(Employee).filter(Employee.id == ticket.employee_id).first()
    if not employee:
        _log(db, case_id, run_id, "employee_lookup", f"Employee {ticket.employee_id} not found in DB")
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "failed",
                "result": {}, "error": f"Employee {ticket.employee_id} not found"}

    complete = []
    missing = []
    for field in REQUIRED_FIELDS:
        value = getattr(employee, field, None)
        if value is not None and str(value).strip():
            complete.append(field)
        else:
            missing.append(field)

    _log(db, case_id, run_id, "employee_info_check",
         f"complete={len(complete)} missing={len(missing)}")

    return {
        "agent": AGENT_NAME,
        "case_id": case_id,
        "status": "completed",
        "result": {
            "employee_id": employee.id,
            "complete_fields": complete,
            "missing_fields": missing,
            "is_complete": len(missing) == 0,
        },
        "error": None,
    }


def _log(db, case_id, run_id, action, details):
    # Writes an audit log entry for the Employee Info Agent
    db.add(AuditLog(case_id=case_id, run_id=run_id, step=AGENT_NAME,
                     actor="agent", action=action, details=details,
                     timestamp=datetime.now(timezone.utc)))
    db.commit()
