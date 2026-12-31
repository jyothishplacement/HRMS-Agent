import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from src.database import SessionLocal, engine, Base
from src.DatabaseModels import (
    Employee, Ticket, Policy, LeaveBalance, PayrollRecord, Approval,
    Project, Milestone, Task,
)

app = FastAPI(title="HireDesk MCP Server", version="1.0.0")


@app.get("/health")
async def health_check():
    import os
    db = SessionLocal()
    from src.database import AuditLog
    ticket_count = db.query(Ticket).count()
    log_count = db.query(AuditLog).count()
    db.close()
    return {
        "status": "ok",
        "tickets": ticket_count,
        "audit_logs": log_count,
        "gemini_key_set": bool(os.getenv("GEMINI_API_KEY")),
    }


def get_db():
    # Provide a SQLAlchemy database session and auto-close it after use
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ===== Authentication =====

class MCPAuth:
    def __init__(self):
        self.sessions: Dict[str, Dict[str, str]] = {}

    def signin(self, employee_id: str, role: str = "employee") -> str:
        # Create a new session token for the given employee and role
        token = str(uuid.uuid4())
        self.sessions[token] = {"employee_id": employee_id, "role": role}
        return token

    def signout(self, token: str):
        # Remove the session associated with the given token
        self.sessions.pop(token, None)

    def get_session(self, token: str) -> Optional[Dict[str, str]]:
        # Return the full session dict (employee_id, role) for the given token
        return self.sessions.get(token)

    def get_employee_id(self, token: str) -> str:
        # Extract the employee_id from the session linked to this token
        s = self.sessions.get(token, {})
        return s.get("employee_id", "") if isinstance(s, dict) else s

    def get_role(self, token: str) -> str:
        # Extract the role (employee, manager, hr_officer, etc.) from the session
        s = self.sessions.get(token, {})
        return s.get("role", "employee") if isinstance(s, dict) else "employee"

auth = MCPAuth()

OPEN_PATHS = {"/mcp/signin", "/mcp/signup", "/mcp/signout", "/mcp/tools/search",
              "/mcp/tools/policy_search", "/docs", "/openapi.json",
              "/mcp/bot/suggestions", "/mcp/bot/chat",
              "/mcp/telemetry/cache_stats"}

OPEN_PREFIXES = (
    "/mcp/telemetry/ticket_workflow/",
    "/mcp/tools/case_get/",
    "/mcp/tools/approvals/",
    "/mcp/telemetry/audit_logs",
    "/mcp/telemetry/notifications",
    "/mcp/telemetry/employees",
    "/mcp/telemetry/projects",
    "/mcp/telemetry/tasks",
    "/mcp/sla/",
    "/mcp/tokens/",
    "/mcp/governance/",
)


def _get_caller(token_str) -> Dict[str, str]:
    # Resolve the calling user's employee_id and role from an auth token
    """Extract caller info from token. Returns {employee_id, role}."""
    if not token_str:
        return {"employee_id": "", "role": "employee"}
    return {
        "employee_id": auth.get_employee_id(token_str),
        "role": auth.get_role(token_str),
    }


from fastapi import Request, Header

async def _extract_token(x_mcp_token: str = Header(default="")) -> str:
    # FastAPI dependency that reads the X-MCP-Token header from the request
    return x_mcp_token

@app.middleware("http")
async def verify_token(request, call_next):
    # Middleware that blocks unauthenticated requests to /mcp/ endpoints
    from starlette.responses import JSONResponse
    path = request.url.path
    if path in OPEN_PATHS or not path.startswith("/mcp/"):
        return await call_next(request)
    if any(path.startswith(prefix) for prefix in OPEN_PREFIXES):
        return await call_next(request)
    token = request.headers.get("X-MCP-Token", "")
    if not token:
        return JSONResponse({"detail": "Sign-in required"}, status_code=401)
    if token not in auth.sessions:
        return JSONResponse({"detail": "Invalid token"}, status_code=403)
    return await call_next(request)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ===== Auth endpoints =====

@app.post("/mcp/signin")
async def signin(employee_id: str, password: str = ""):
    """Authenticate with employee ID and password. Role is determined from the database."""
    db = SessionLocal()
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    db.close()
    if not emp:
        raise HTTPException(status_code=404, detail=f"Employee {employee_id} not found")
    from src.auth import verify_password
    if not emp.password_hash or not verify_password(password, emp.password_hash):
        raise HTTPException(status_code=401, detail="Invalid password")
    token = auth.signin(employee_id, emp.role)
    return {"token": token, "employee_id": employee_id, "role": emp.role, "name": emp.name}

@app.post("/mcp/signup")
async def signup(
    employee_id: str,
    password: str,
    name: str,
    department: str = "General",
    country: str = "US",
    manager_id: Optional[str] = None,
):
    """Register a new employee. New signups are always assigned the 'employee' role."""
    if not employee_id or not password or not name:
        raise HTTPException(status_code=400, detail="employee_id, password, and name are required")
    if len(password) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters")

    db = SessionLocal()
    existing = db.query(Employee).filter(Employee.id == employee_id).first()
    if existing:
        db.close()
        raise HTTPException(status_code=409, detail=f"Employee ID '{employee_id}' already exists")

    if manager_id:
        mgr = db.query(Employee).filter(Employee.id == manager_id).first()
        if not mgr:
            db.close()
            raise HTTPException(status_code=404, detail=f"Manager '{manager_id}' not found")

    from src.auth import hash_password
    emp = Employee(
        id=employee_id,
        name=name,
        department=department,
        country=country,
        role="employee",
        manager_id=manager_id,
        password_hash=hash_password(password),
    )
    db.add(emp)
    db.commit()
    db.close()

    token = auth.signin(employee_id, "employee")
    return {
        "token": token,
        "employee_id": employee_id,
        "name": name,
        "role": "employee",
        "message": "Account created successfully",
    }


@app.post("/mcp/signout")
async def signout(token: str):
    # Ends the user's session by removing their auth token
    auth.signout(token)
    return {"status": "signed out"}


# ===== Policy Search =====

@app.post("/mcp/tools/policy_search")
async def policy_search(query: str, category: Optional[str] = None,
                        country: Optional[str] = None, version: Optional[str] = None,
                        token: str = Depends(_extract_token)) -> Dict[str, Any]:
    # Search HR policies by keyword with optional country/category/version filters
    db = SessionLocal()
    q = db.query(Policy)
    if category:
        q = q.filter(Policy.category == category)
    if country:
        q = q.filter(Policy.country.in_([country, "all"]))
    if version:
        q = q.filter(Policy.version == version)
    policies = q.all()
    db.close()

    results = []
    for p in policies:
        if query and query.lower() not in p.title.lower() and query.lower() not in p.body.lower():
            continue
        results.append({
            "id": p.id,
            "title": p.title,
            "body": p.body[:200] + "..." if len(p.body) > 200 else p.body,
            "version": p.version,
            "effective_date": p.effective_date,
            "expiry_date": p.expiry_date,
        })
    return {"results": results, "total": len(results)}


# ===== Leave Balance =====

@app.post("/mcp/tools/leave_balance")
async def leave_balance(employee_id: str, leave_type: Optional[str] = None,
                        token: str = Depends(_extract_token)) -> Dict[str, Any]:
    # Return leave balance for an employee, with RBAC cross-employee check
    if token:
        emp_id = auth.sessions.get(token, "")
        if emp_id and emp_id != employee_id:
            db_check = SessionLocal()
            caller = db_check.query(Employee).filter(Employee.id == emp_id).first()
            db_check.close()
            if caller and caller.role not in ("hr_officer", "manager", "admin"):
                raise HTTPException(status_code=403, detail="Access denied")

    db = SessionLocal()
    q = db.query(LeaveBalance).filter(LeaveBalance.employee_id == employee_id)
    if leave_type:
        q = q.filter(LeaveBalance.leave_type == leave_type)
    records = q.all()
    db.close()

    if not records:
        raise HTTPException(status_code=404, detail="Employee not found or no leave records")

    if leave_type:
        r = records[0]
        return {"balance": r.balance, "used": r.used, "entitlement": r.entitlement,
                "year": r.year, "leave_type": r.leave_type}

    balances = {}
    for r in records:
        balances[r.leave_type] = {"balance": r.balance, "used": r.used,
                                   "entitlement": r.entitlement, "year": r.year}
    return {"balances": balances}


# ===== Payroll Lookup =====

@app.post("/mcp/tools/payroll_lookup")
async def payroll_lookup(employee_id: str, info_type: str,
                         token: str = Depends(_extract_token)) -> Dict[str, Any]:
    # Lookup payroll data (salary/currency) — own-data-only access enforced
    if token:
        emp_id = auth.sessions.get(token, "")
        if emp_id and emp_id != employee_id:
            raise HTTPException(status_code=403, detail="Access denied - employee can only access their own data")

    if info_type == "bank_details":
        raise HTTPException(status_code=403, detail="Bank details require direct system access")

    db = SessionLocal()
    record = db.query(PayrollRecord).filter(PayrollRecord.employee_id == employee_id).first()
    db.close()

    if not record:
        raise HTTPException(status_code=404, detail="Employee not found")

    if info_type == "salary":
        return {"salary": record.salary, "currency": record.currency}
    raise HTTPException(status_code=400, detail=f"Unknown info_type: {info_type}")


# ===== Case Create =====

@app.post("/mcp/tools/case_create")
async def case_create(employee_id: str, category: str, priority: str,
                      channel: str, subject: str, description: Optional[str] = None,
                      attachments: Optional[List[str]] = None,
                      token: str = Depends(_extract_token)) -> Dict[str, Any]:
    # Creates a new HR ticket with a generated case ID, sets SLA due date, and stores it in the database
    if token:
        emp_id = auth.sessions.get(token, "")
        if emp_id and emp_id != employee_id:
            raise HTTPException(status_code=403, detail="Access denied")

    now = datetime.now(timezone.utc)
    case_id = f"HRT-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    history = [{"action": "created", "by": employee_id, "at": now.isoformat(), "status": "open"}]

    db = SessionLocal()
    ticket = Ticket(
        case_id=case_id,
        employee_id=employee_id,
        category=category,
        priority=priority,
        status="open",
        channel=channel,
        subject=subject,
        description=description,
        attachments=attachments or [],
        history=history,
        multi_area=category in ["salary", "access", "relocation"],
        due_date=now + timedelta(days=5),
        created_at=now,
        updated_at=now,
    )
    db.add(ticket)
    db.commit()
    db.close()

    return {
        "case_id": case_id,
        "status": "open",
        "due_date": (now + timedelta(days=5)).isoformat(),
        "assigned_to": None,
    }


# ===== Case Update =====

ADMIN_ACTIONS = {"assign", "escalate", "close", "change_priority"}
APPROVAL_ACTIONS = {"approve", "reject", "send_back"}
APPROVAL_ROLES = {"hr_officer", "payroll_officer", "admin", "manager"}
COMMENT_ROLES = {"employee", "manager", "hr_officer", "payroll_officer", "admin"}
ADMIN_ROLES = {"hr_officer", "admin"}

PAY_CATEGORIES = {"salary", "leaving"}


@app.post("/mcp/tools/case_update")
async def case_update(case_id: str, action: str, value: Optional[str] = None,
                      approved_by: Optional[str] = None,
                      token: str = Depends(_extract_token)) -> Dict[str, Any]:
    # Updates a ticket: approve, reject, send_back, assign, comment, escalate, close, reopen, or change_priority
    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        db.close()
        raise HTTPException(status_code=404, detail="Case not found")

    caller = _get_caller(token)
    caller_role = caller["role"]
    caller_id = caller["employee_id"]

    if action in ADMIN_ACTIONS and caller_role not in ADMIN_ROLES:
        db.close()
        raise HTTPException(status_code=403, detail=f"Action '{action}' requires hr_officer or admin role (you are {caller_role})")

    # AR1: Self-approval block — nobody can approve their own request
    if action in APPROVAL_ACTIONS and caller_id == ticket.employee_id:
        db.close()
        raise HTTPException(status_code=403, detail="You cannot approve, reject, or send back your own ticket (AR1)")

    if action in APPROVAL_ACTIONS and caller_role not in APPROVAL_ROLES:
        db.close()
        raise HTTPException(status_code=403, detail=f"Action '{action}' requires manager, hr_officer, payroll_officer, or admin role")

    if action == "comment" and caller_role == "employee" and ticket.employee_id != caller_id:
        db.close()
        raise HTTPException(status_code=403, detail="Employees can only comment on their own tickets")

    if action == "reopen" and caller_role == "employee" and ticket.employee_id != caller_id:
        db.close()
        raise HTTPException(status_code=403, detail="Employees can only reopen their own tickets")

    actor = caller_id
    now = datetime.now(timezone.utc)
    history = list(ticket.history or [])

    if action == "approve":
        ticket.status = "approved"
        history.append({"action": "approved", "by": actor, "reason": value or "", "at": now.isoformat()})
        db.add(Approval(
            case_id=case_id, action="approve", approver=actor,
            approved_at=now, reason=value or "",
            affects_pay=ticket.category in PAY_CATEGORIES,
            affects_employment=ticket.category == "leaving",
            status="approved",
        ))
    elif action == "reject":
        ticket.status = "closed"
        ticket.closed_at = now
        history.append({"action": "rejected", "by": actor, "reason": value or "", "at": now.isoformat()})
        db.add(Approval(
            case_id=case_id, action="reject", approver=actor,
            approved_at=now, reason=value or "",
            affects_pay=ticket.category in PAY_CATEGORIES,
            affects_employment=ticket.category == "leaving",
            status="rejected",
        ))
    elif action == "send_back":
        ticket.status = "open"
        history.append({"action": "sent_back", "by": actor, "reason": value or "", "at": now.isoformat()})
        db.add(Approval(
            case_id=case_id, action="send_back", approver=actor,
            approved_at=now, reason=value or "",
            affects_pay=ticket.category in PAY_CATEGORIES,
            affects_employment=ticket.category == "leaving",
            status="pending",
        ))
    elif action == "assign":
        ticket.owner = value
        ticket.status = "pending"
        history.append({"action": "assigned", "to": value, "by": actor, "at": now.isoformat()})
    elif action == "comment":
        history.append({"action": "comment", "by": approved_by or actor, "comment": value, "at": now.isoformat()})
    elif action == "escalate":
        ticket.priority = "urgent" if ticket.priority != "urgent" else "high"
        history.append({"action": "escalated", "to": ticket.priority, "by": actor, "at": now.isoformat()})
    elif action == "close":
        ticket.status = "closed"
        ticket.closed_at = now
        history.append({"action": "closed", "by": actor, "at": now.isoformat()})
    elif action == "reopen":
        ticket.status = "open"
        history.append({"action": "reopened", "by": actor, "at": now.isoformat()})
    elif action == "change_priority":
        new_pri = value if value in ["low", "medium", "high", "urgent"] else ticket.priority
        ticket.priority = new_pri
        history.append({"action": "priority_changed", "to": new_pri, "by": actor, "at": now.isoformat()})

    ticket.history = history
    ticket.updated_at = now
    db.commit()
    result = {"case_id": case_id, "new_status": ticket.status, "new_priority": ticket.priority, "updated_by": actor}
    db.close()
    return result


@app.get("/mcp/tools/approvals/{case_id}")
async def get_approvals(case_id: str) -> Dict[str, Any]:
    # Returns the approval history records for a specific ticket
    db = SessionLocal()
    approvals = db.query(Approval).filter(Approval.case_id == case_id).order_by(Approval.approved_at.desc()).all()
    db.close()
    return {"approvals": [{
        "id": a.id, "case_id": a.case_id, "action": a.action,
        "approver": a.approver, "approved_at": str(a.approved_at),
        "reason": a.reason, "affects_pay": a.affects_pay,
        "affects_employment": a.affects_employment, "status": a.status,
    } for a in approvals]}


# ===== Case Get =====

@app.get("/mcp/tools/case_get/{case_id}")
async def case_get(case_id: str, token: str = Depends(_extract_token)) -> Dict[str, Any]:
    # Returns full ticket details for a specific case ID
    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    db.close()
    if not ticket:
        raise HTTPException(status_code=404, detail="Case not found")
    return _ticket_to_dict(ticket)


# ===== Search =====

@app.post("/mcp/tools/search")
async def search(q: Optional[str] = None, category: Optional[str] = None,
                 priority: Optional[str] = None, status: Optional[str] = None,
                 employee: Optional[str] = None,
                 token: str = Depends(_extract_token)) -> Dict[str, Any]:
    # Searches tickets with RBAC filtering: employees see own, managers see team, HR/admin see all
    db = SessionLocal()
    query = db.query(Ticket)

    caller = _get_caller(token)
    caller_role = caller["role"]
    caller_id = caller["employee_id"]

    if caller_role == "employee" and caller_id:
        query = query.filter(Ticket.employee_id == caller_id)
    elif caller_role == "manager" and caller_id:
        reports = db.query(Employee.id).filter(Employee.manager_id == caller_id).all()
        visible = {caller_id} | {r[0] for r in reports}
        query = query.filter(Ticket.employee_id.in_(visible))

    if category:
        query = query.filter(Ticket.category == category)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if status:
        query = query.filter(Ticket.status == status)
    if employee:
        query = query.filter(Ticket.employee_id == employee)
    if q:
        query = query.filter(Ticket.subject.ilike(f"%{q}%") | Ticket.case_id.ilike(f"%{q}%"))

    tickets = query.order_by(Ticket.created_at.desc()).all()
    db.close()

    summaries = [_ticket_summary(t) for t in tickets]
    return {"results": summaries, "total": len(summaries)}


def _ticket_to_dict(t: Ticket) -> Dict[str, Any]:
    # Converts a Ticket ORM object into a full dictionary with all fields for API responses
    return {
        "case_id": t.case_id,
        "employee_id": t.employee_id,
        "category": t.category,
        "priority": t.priority,
        "status": t.status,
        "subject": t.subject,
        "description": t.description,
        "channel": t.channel,
        "owner": t.owner,
        "response": t.response or "",
        "created_at": t.created_at.isoformat() if t.created_at else "",
        "updated_at": t.updated_at.isoformat() if t.updated_at else "",
        "closed_at": t.closed_at.isoformat() if t.closed_at else None,
        "due_date": t.due_date.isoformat() if t.due_date else None,
        "history": t.history or [],
        "attachments": t.attachments or [],
        "multi_area": t.multi_area or False,
    }


def _ticket_summary(t: Ticket) -> Dict[str, Any]:
    # Converts a Ticket ORM object into a summary dictionary for search result listings
    return {
        "case_id": t.case_id,
        "employee_id": t.employee_id,
        "category": t.category,
        "priority": t.priority,
        "status": t.status,
        "subject": t.subject,
        "description": t.description or "",
        "channel": t.channel,
        "created_at": t.created_at.isoformat() if t.created_at else "",
        "updated_at": t.updated_at.isoformat() if t.updated_at else "",
        "closed_at": t.closed_at.isoformat() if t.closed_at else None,
        "due_date": t.due_date.isoformat() if t.due_date else None,
        "owner": t.owner or "",
        "response": t.response or "",
        "history": t.history or [],
        "attachments": t.attachments or [],
        "multi_area": t.multi_area or False,
        "tasks": [],
    }


# ===== Sync wrappers (used by start.py and tests) =====

def sync_case_create(employee_id, category, priority, channel, subject,
                     description=None, attachments=None):
    # Synchronous wrapper for ticket creation, used by start.py and tests (not async)
    now = datetime.now(timezone.utc)
    case_id = f"HRT-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    history = [{"action": "created", "by": employee_id, "at": now.isoformat(), "status": "open"}]

    db = SessionLocal()
    ticket = Ticket(
        case_id=case_id, employee_id=employee_id, category=category,
        priority=priority, status="open", channel=channel, subject=subject,
        description=description, attachments=attachments or [], history=history,
        multi_area=category in ["salary", "access", "relocation"],
        due_date=now + timedelta(days=5), created_at=now, updated_at=now,
    )
    db.add(ticket)
    db.commit()
    db.close()
    return {"case_id": case_id, "status": "open",
            "due_date": (now + timedelta(days=5)).isoformat(), "assigned_to": None}


def sync_case_update(case_id, action, value=None, approved_by=None):
    # Synchronous wrapper for ticket updates (comment, escalate, close, reopen), used by tests
    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        db.close()
        return {"error": "Case not found"}

    now = datetime.now(timezone.utc)
    history = list(ticket.history or [])
    actor = approved_by or "system"

    if action == "comment":
        history.append({"action": "comment", "by": actor, "comment": value, "at": now.isoformat()})
    elif action == "escalate":
        ticket.priority = "urgent" if ticket.priority != "urgent" else "high"
        history.append({"action": "escalated", "to": ticket.priority, "by": "system", "at": now.isoformat()})
    elif action == "close":
        ticket.status = "closed"
        ticket.closed_at = now
        history.append({"action": "closed", "by": "system", "at": now.isoformat()})
    elif action == "reopen":
        ticket.status = "open"
        history.append({"action": "reopened", "by": "system", "at": now.isoformat()})

    ticket.history = history
    ticket.updated_at = now
    db.commit()
    result = {"case_id": case_id, "new_status": ticket.status, "new_priority": ticket.priority}
    db.close()
    return result


def sync_search(q=None, category=None, priority=None, status=None,
                employee=None, token=None):
    # Synchronous wrapper for ticket search with optional filters, used by tests
    db = SessionLocal()
    query = db.query(Ticket)
    if q:
        query = query.filter(Ticket.subject.ilike(f"%{q}%") | Ticket.case_id.ilike(f"%{q}%"))
    if category:
        query = query.filter(Ticket.category == category)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if status:
        query = query.filter(Ticket.status == status)
    if employee:
        query = query.filter(Ticket.employee_id == employee)

    tickets = query.order_by(Ticket.created_at.desc()).all()
    db.close()
    summaries = [_ticket_summary(t) for t in tickets]
    return {"results": summaries, "total": len(summaries)}


# ===== Workflow endpoint =====

@app.post("/mcp/tools/run_workflow")
async def run_workflow(case_id: str, token: str = Depends(_extract_token)) -> Dict[str, Any]:
    """Run the full 9-agent workflow pipeline for a ticket."""
    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    db.close()
    if not ticket:
        raise HTTPException(status_code=404, detail="Case not found")

    caller = _get_caller(token)
    from src.workflow import run_ticket_workflow
    result = run_ticket_workflow(case_id, caller_role=caller["role"])
    return result


# ===== Telemetry endpoints (for React UI) =====

@app.get("/mcp/telemetry/audit_logs")
async def get_audit_logs(limit: int = 200):
    # Returns the most recent audit log entries for the telemetry dashboard
    from src.database import AuditLog
    db = SessionLocal()
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
    result = [{
        "case_id": l.case_id, "run_id": l.run_id, "step": l.step,
        "actor": l.actor, "action": l.action,
        "details": l.details, "timestamp": str(l.timestamp),
    } for l in logs]
    db.close()
    return {"logs": result, "total": len(result)}


@app.get("/mcp/telemetry/ticket_workflow/{case_id}")
async def get_ticket_workflow(case_id: str):
    # Returns the full AI agent workflow execution data for a single ticket
    from src.database import AuditLog
    import json as _json

    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        db.close()
        raise HTTPException(status_code=404, detail="Ticket not found")

    logs = db.query(AuditLog).filter(
        AuditLog.case_id == case_id
    ).order_by(AuditLog.timestamp.asc()).all()

    runs = sorted(set(l.run_id for l in logs if l.run_id and l.run_id != "notification"))

    events = []
    llm_calls = []
    tool_hooks = []
    agents_seen = set()
    total_tokens = 0
    total_cost = 0.0
    failed_steps = 0
    retry_count = 0

    for l in logs:
        evt = {
            "id": l.id,
            "run_id": l.run_id,
            "step": l.step,
            "actor": l.actor,
            "action": l.action,
            "details": l.details,
            "timestamp": str(l.timestamp),
        }
        events.append(evt)

        if l.actor and l.actor not in ("system", "hook", "chat_bot", "gemini"):
            agents_seen.add(l.actor)

        if l.action == "llm_call" and l.details:
            try:
                d = _json.loads(l.details)
                llm_calls.append({
                    "agent": l.step,
                    "model": d.get("model", ""),
                    "input_tokens": d.get("input_tokens", 0),
                    "output_tokens": d.get("output_tokens", 0),
                    "cost": d.get("cost", 0),
                    "latency_ms": d.get("latency_ms", 0),
                    "error": d.get("error"),
                    "timestamp": str(l.timestamp),
                })
                total_tokens += d.get("input_tokens", 0) + d.get("output_tokens", 0)
                total_cost += d.get("cost", 0) or 0
            except (_json.JSONDecodeError, TypeError):
                pass

        if l.step in ("PreToolUse", "PostToolUse"):
            tool_hooks.append(evt)

        if "failed" in (l.action or "").lower():
            failed_steps += 1
        if "retry" in (l.action or "").lower():
            retry_count += 1

    workflow_steps = []

    _STEP_NORMALIZE = {
        "intake": "intake",
        "triage": "triage",
        "ticket_triage": "triage",
        "employee_info": "employee_info",
        "employeeinformationagent": "employee_info",
        "orchestrate": "orchestrate",
        "ticket_orchestrator": "orchestrate",
        "route": "orchestrate",
        "policy_lookup": "policy",
        "policy_knowledge": "policy",
        "policyknowledge": "policy",
        "hr_resolution": "hr_resolution",
        "hrresolutionagent": "hr_resolution",
        "payroll_lookup": "payroll",
        "payroll_support": "payroll",
        "payrollsupportagent": "payroll",
        "project_lookup": "project",
        "projectmanagementagent": "project",
        "analytics_run": "analytics",
        "analyticsagent": "analytics",
        "validate": "validate",
        "quality_validation": "validate",
        "qualityvalidationagent": "validate",
        "synthesize": "synthesize",
        "approve": "approve",
        "close": "close",
        "challenge": "challenge",
        "backup_escalation": "backup_escalation",
    }
    _STEP_DISPLAY = {
        "intake": "Intake",
        "triage": "Triage Agent",
        "employee_info": "Employee Info",
        "orchestrate": "Orchestrator",
        "policy": "Policy Agent",
        "hr_resolution": "HR Resolution",
        "payroll": "Payroll Agent",
        "project": "Project Agent",
        "analytics": "Analytics Agent",
        "validate": "Quality Validation",
        "synthesize": "Synthesize",
        "approve": "Approval Gate",
        "close": "Close",
        "challenge": "Challenge",
        "backup_escalation": "Backup Escalation",
    }
    step_order = ["intake", "triage", "employee_info", "orchestrate",
                  "policy", "hr_resolution", "payroll", "project",
                  "analytics", "validate", "synthesize", "approve", "close",
                  "challenge", "backup_escalation"]

    seen_steps = {}
    for l in logs:
        raw = (l.step or "").lower().strip()
        if raw in ("pretooluse", "posttooluse", "cache", "llm", "notify", "bot", "mcp",
                    "bot_intent", "token_budget", "alert", "batch_processing"):
            continue
        if l.action == "llm_call" or l.action == "cache_set" or l.action == "cache_hit":
            continue
        normalized = _STEP_NORMALIZE.get(raw, raw)
        if normalized not in seen_steps:
            seen_steps[normalized] = {
                "step": normalized,
                "display": _STEP_DISPLAY.get(normalized, l.step),
                "actor": l.actor,
                "action": l.action,
                "status": "completed",
                "timestamp": str(l.timestamp),
                "details": l.details,
            }
        entry = seen_steps[normalized]
        if "failed" in (l.action or "").lower():
            entry["status"] = "failed"
        elif "pending" in (l.action or "").lower() or "approval_required" in (l.action or "").lower():
            entry["status"] = "pending"

    for key in step_order:
        if key in seen_steps:
            workflow_steps.append(seen_steps[key])
    for key, val in seen_steps.items():
        if key not in step_order:
            workflow_steps.append(val)

    first_ts = logs[0].timestamp if logs else None
    last_ts = logs[-1].timestamp if logs else None
    duration_ms = int((last_ts - first_ts).total_seconds() * 1000) if first_ts and last_ts else 0

    db.close()
    return {
        "case_id": case_id,
        "ticket": {
            "subject": ticket.subject,
            "category": ticket.category,
            "priority": ticket.priority,
            "status": ticket.status,
            "employee_id": ticket.employee_id,
            "owner": ticket.owner,
            "created_at": str(ticket.created_at) if ticket.created_at else None,
            "response": ticket.response,
        },
        "runs": runs,
        "metrics": {
            "agents_involved": len(agents_seen),
            "total_execution_ms": duration_ms,
            "llm_calls": len(llm_calls),
            "total_tokens": total_tokens,
            "tools_executed": len([h for h in tool_hooks if h["step"] == "PreToolUse"]),
            "failed_steps": failed_steps,
            "retry_count": retry_count,
            "estimated_cost": round(total_cost, 6),
        },
        "workflow_steps": workflow_steps,
        "events": events,
        "llm_calls": llm_calls,
        "tool_hooks": tool_hooks,
    }


@app.get("/mcp/telemetry/cache_stats")
async def get_cache_stats():
    # Returns cache performance statistics (hits, misses, hit rate, entries by agent)
    from src.cache import cache_stats
    return cache_stats()


@app.get("/mcp/telemetry/notifications")
async def get_notifs(employee_id: str = ""):
    # Returns all notifications for an employee (both read and unread)
    from src.operations import get_notifications
    return {"notifications": get_notifications(employee_id, unread_only=False)}


@app.get("/mcp/telemetry/tasks")
async def get_tasks_api():
    # Returns all project tasks with their associated project name for the tasks dashboard
    db = SessionLocal()
    from src.DatabaseModels import Task as TaskModel, Project as ProjectModel
    tasks = db.query(TaskModel).all()
    result = []
    for t in tasks:
        project = db.query(ProjectModel).filter(ProjectModel.id == t.project_id).first()
        result.append({
            "id": t.id, "name": t.name, "status": t.status,
            "priority": t.priority, "owner": t.owner,
            "project_name": project.name if project else "Unlinked",
            "project_id": t.project_id,
            "due_date": str(t.due_date) if t.due_date else None,
            "description": t.description or "",
        })
    db.close()
    return {"tasks": result}


@app.get("/mcp/telemetry/employees")
async def get_employees():
    # Returns all employee records with id, name, department, country, role, and manager
    db = SessionLocal()
    emps = db.query(Employee).all()
    result = [{"id": e.id, "name": e.name, "department": e.department,
               "country": e.country, "role": e.role, "manager_id": e.manager_id} for e in emps]
    db.close()
    return {"employees": result}


@app.get("/mcp/telemetry/projects")
async def get_projects():
    # Returns all projects with milestones, tasks, progress counts, and overdue task counts
    db = SessionLocal()
    projects = db.query(Project).all()
    today = datetime.now(timezone.utc).date()
    result = []
    for p in projects:
        milestones = db.query(Milestone).filter(Milestone.project_id == p.id).all()
        tasks = db.query(Task).filter(Task.project_id == p.id).all()
        overdue_tasks = [
            t for t in tasks
            if t.due_date and t.due_date.date() < today and t.status not in ("completed",)
        ] if tasks else []
        result.append({
            "id": p.id, "name": p.name, "owner": p.owner,
            "description": p.description, "status": p.status,
            "country": getattr(p, "country", None),
            "start_date": str(p.start_date) if p.start_date else None,
            "end_date": str(p.end_date) if p.end_date else None,
            "milestones": [
                {"id": m.id, "name": m.name, "status": m.status,
                 "due_date": str(m.due_date) if m.due_date else None}
                for m in milestones
            ],
            "tasks": [
                {"id": t.id, "name": t.name, "status": t.status,
                 "priority": t.priority, "owner": t.owner,
                 "due_date": str(t.due_date) if t.due_date else None}
                for t in tasks
            ],
            "tasks_total": len(tasks),
            "tasks_done": sum(1 for t in tasks if t.status == "completed"),
            "tasks_overdue": len(overdue_tasks),
            "milestones_total": len(milestones),
            "milestones_done": sum(1 for m in milestones if m.status == "completed"),
        })
    db.close()
    return {"projects": result}


# ===== SLA endpoints =====

@app.get("/mcp/sla/status")
async def sla_status(case_id: str):
    # Returns the SLA status (ok/warning/breached) for a specific ticket
    from src.sla import check_sla_status
    return check_sla_status(case_id)


@app.get("/mcp/sla/near_breach")
async def sla_near_breach():
    # Returns tickets that are approaching or have breached their SLA deadlines
    from src.sla import get_near_breach_tickets
    return {"tickets": get_near_breach_tickets()}


@app.get("/mcp/sla/targets")
async def sla_targets():
    # Returns the SLA target definitions for each priority level
    from src.sla import SLA_TARGETS
    return {"targets": SLA_TARGETS}


@app.get("/mcp/tokens/savings")
async def token_savings():
    # Returns available token-saving strategies with estimated savings percentages
    from src.sla import get_token_saving_options, compare_token_savings
    return {"options": get_token_saving_options()}


@app.get("/mcp/tokens/agent_scope")
async def agent_scope(agent_name: str = ""):
    # Returns the can_do/cannot_do/forbidden lists for a specific agent or all agents
    from src.sla import get_agent_scope, AGENT_SCOPE
    if agent_name:
        return get_agent_scope(agent_name) or {"error": "Agent not found"}
    return {"agents": AGENT_SCOPE}


@app.get("/mcp/tokens/handover_rules")
async def handover_rules():
    # Returns the human escalation rules mapped by ticket category
    from src.sla import get_handover_rules
    return {"rules": get_handover_rules()}


# ===== Governance endpoints =====

@app.get("/mcp/governance/agent_register")
async def agent_register():
    # Returns the registry of all 9 agents with their ID, file, owner, tools, and LLM usage
    from src.governance import get_agent_register
    return {"agents": get_agent_register()}


@app.post("/mcp/governance/dry_run")
async def dry_run(case_id: str, token: str = Depends(_extract_token)):
    # Simulates the workflow pipeline for a ticket without changing any records
    caller = _get_caller(token)
    from src.governance import dry_run_ticket
    return dry_run_ticket(case_id, caller["role"])


@app.post("/mcp/governance/challenge")
async def challenge(case_id: str, reason: str, token: str = Depends(_extract_token)):
    # Submits an employee's challenge against a ticket decision for human review
    caller = _get_caller(token)
    from src.governance import challenge_outcome
    return challenge_outcome(case_id, caller["employee_id"], reason)


@app.post("/mcp/governance/check_stale_approvals")
async def stale_approvals():
    # Finds and escalates approvals that have been pending beyond the timeout threshold
    from src.governance import check_stale_approvals
    return {"escalated": check_stale_approvals()}


@app.get("/mcp/governance/alerts")
async def alerts(unacknowledged_only: bool = True):
    # Returns active system alerts (failures, cost spikes, budget exceeded)
    from src.governance import get_alerts
    return {"alerts": get_alerts(unacknowledged_only)}


@app.post("/mcp/governance/acknowledge_alert")
async def ack_alert(alert_id: str):
    # Marks a specific alert as acknowledged so it no longer appears in active alerts
    from src.governance import acknowledge_alert
    return {"acknowledged": acknowledge_alert(alert_id)}


@app.get("/mcp/governance/budget")
async def budget():
    # Returns the current daily token budget usage, remaining, and percentage consumed
    from src.governance import get_budget_status
    return get_budget_status()


# ===== Chat Bot endpoint =====

@app.post("/mcp/bot/chat")
async def bot_chat(
    message: str,
    employee_id: str = "",
    role: str = "employee",
):
    """Conversational AI bot endpoint. Routes through intent detection + agents."""
    from src.bot import chat
    if not employee_id:
        raise HTTPException(status_code=400, detail="employee_id required")
    result = chat(message=message, employee_id=employee_id, role=role)
    return result


@app.get("/mcp/bot/suggestions")
async def bot_suggestions(employee_id: str = ""):
    # Returns context-aware quick-reply suggestions based on the employee's open tickets
    """Quick-reply suggestions based on employee context."""
    db = SessionLocal()
    open_tickets = db.query(Ticket).filter(
        Ticket.employee_id == employee_id, Ticket.status.in_(["open", "pending"])
    ).count()
    db.close()
    suggestions = [
        "What's the leave policy?",
        "Check my leave balance",
        "What's my salary info?",
    ]
    if open_tickets > 0:
        suggestions.insert(0, "Check my ticket status")
    suggestions.append("I need to speak to someone")
    return {"suggestions": suggestions, "open_tickets": open_tickets}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
