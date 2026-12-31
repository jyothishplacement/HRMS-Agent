"""Governance capabilities — backup approver (AR2), challenge mechanism (AR3),
agent register (AR8), dry-run mode (AR6), token budget (MT5), failure alerts (OB6)."""
import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional

from src.database import SessionLocal, AuditLog
from src.DatabaseModels import Ticket, Approval, Employee


# ═══════════════════════════════════════════════════════════════
# AR2 — Backup Approver Escalation
# ═══════════════════════════════════════════════════════════════

APPROVAL_TIMEOUT_HOURS = 4

# Escalation chain: if current owner's role doesn't act, escalate to this role
ESCALATION_CHAIN = {
    "manager": "hr_officer",
    "payroll_officer": "hr_officer",
    "hr_officer": "admin",
    "admin": "hr_officer",
}


def _find_backup_by_role(current_owner_id: str, category: str, db) -> tuple:
    """Find a backup approver by escalating up the role chain.
    Returns (employee_id, role, name) or (None, None, None)."""
    current_owner = db.query(Employee).filter(Employee.id == current_owner_id).first() if current_owner_id else None
    current_role = current_owner.role if current_owner else "employee"
    backup_role = ESCALATION_CHAIN.get(current_role, "hr_officer")

    backup = db.query(Employee).filter(
        Employee.role == backup_role,
        Employee.id != current_owner_id,
    ).first()
    if backup:
        return backup.id, backup.role, backup.name

    # Last resort: find any HR officer or admin
    fallback = db.query(Employee).filter(
        Employee.role.in_(["hr_officer", "admin"]),
        Employee.id != current_owner_id,
    ).first()
    if fallback:
        return fallback.id, fallback.role, fallback.name
    return None, None, None


def check_stale_approvals() -> List[Dict[str, Any]]:
    """Find approvals pending longer than timeout, escalate to backup based on role chain."""
    db = SessionLocal()
    cutoff = datetime.now(timezone.utc) - timedelta(hours=APPROVAL_TIMEOUT_HOURS)
    stale_tickets = db.query(Ticket).filter(
        Ticket.status == "pending",
        Ticket.created_at <= cutoff,
    ).all()

    escalated = []
    for ticket in stale_tickets:
        history = list(ticket.history or [])
        already_escalated = any(h.get("action") == "backup_escalated" for h in history)
        if already_escalated:
            continue

        backup_id, backup_role, backup_name = _find_backup_by_role(
            ticket.owner, ticket.category, db
        )
        if not backup_id:
            continue

        history.append({
            "action": "backup_escalated",
            "from": ticket.owner or "unassigned",
            "to": backup_id,
            "to_role": backup_role,
            "reason": f"No action after {APPROVAL_TIMEOUT_HOURS}h",
            "at": datetime.now(timezone.utc).isoformat(),
        })
        ticket.history = history
        ticket.owner = backup_id

        db.add(AuditLog(
            case_id=ticket.case_id, run_id="governance",
            step="backup_escalation", actor="system",
            action="backup_escalated",
            details=f"Escalated from {ticket.owner} to {backup_id} ({backup_role}) after {APPROVAL_TIMEOUT_HOURS}h timeout",
            timestamp=datetime.now(timezone.utc),
        ))

        from src.operations import notify
        notify(ticket.case_id, backup_id, "escalation_assigned",
               f"Ticket {ticket.case_id} has been escalated to you after {APPROVAL_TIMEOUT_HOURS}h without action.")

        escalated.append({
            "case_id": ticket.case_id,
            "category": ticket.category,
            "previous_owner": ticket.owner,
            "backup_approver": backup_id,
            "backup_role": backup_role,
            "backup_name": backup_name,
            "hours_pending": round((datetime.now(timezone.utc) - ticket.created_at).total_seconds() / 3600, 1),
        })

    db.commit()
    db.close()
    return escalated


# ═══════════════════════════════════════════════════════════════
# AR3 — Challenge / Human Review
# ═══════════════════════════════════════════════════════════════

def challenge_outcome(
    case_id: str,
    employee_id: str,
    reason: str,
) -> Dict[str, Any]:
    # Lets an employee dispute a closed/pending ticket decision and assigns a human reviewer
    """Employee challenges a ticket outcome. Creates a review request."""
    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        db.close()
        return {"error": "Ticket not found"}

    if ticket.employee_id != employee_id:
        db.close()
        return {"error": "You can only challenge your own tickets"}

    if ticket.status not in ("closed", "pending"):
        db.close()
        return {"error": f"Cannot challenge ticket with status '{ticket.status}'"}

    challenge_id = f"CHG-{uuid.uuid4().hex[:8].upper()}"
    # Assign a human reviewer — always an HR officer or admin, never the ticket owner
    reviewer_emp = db.query(Employee).filter(
        Employee.role.in_(["hr_officer", "admin"]),
        Employee.id != employee_id,
        Employee.id != (ticket.owner or ""),
    ).first()
    reviewer = reviewer_emp.id if reviewer_emp else "HR001"

    history = list(ticket.history or [])
    history.append({
        "action": "challenged",
        "by": employee_id,
        "reason": reason[:500],
        "challenge_id": challenge_id,
        "reviewer": reviewer,
        "at": datetime.now(timezone.utc).isoformat(),
    })
    ticket.history = history
    ticket.status = "pending"

    db.add(AuditLog(
        case_id=case_id, run_id="governance",
        step="challenge", actor=employee_id,
        action="outcome_challenged",
        details=f"challenge_id={challenge_id} reviewer={reviewer} reason={reason[:200]}",
        timestamp=datetime.now(timezone.utc),
    ))
    db.commit()
    db.close()

    return {
        "challenge_id": challenge_id,
        "case_id": case_id,
        "status": "pending_review",
        "reviewer": reviewer,
        "message": f"Your challenge has been registered ({challenge_id}). "
                   f"It will be reviewed by {reviewer}.",
    }


# ═══════════════════════════════════════════════════════════════
# AR8 — Agent Register
# ═══════════════════════════════════════════════════════════════

AGENT_REGISTER = [
    {
        "id": "AG-001", "name": "Ticket Orchestrator",
        "file": "src/agents/ticket_orchestrator.py",
        "owner": "Jyothish Boyina", "version": "1.0.0",
        "purpose": "Route tickets to appropriate subagents by category and multi-area detection",
        "tools": ["DB: Ticket, Employee"],
        "llm": False, "model": None,
        "retirement_date": None,
        "status": "active",
    },
    {
        "id": "AG-003", "name": "Ticket Triage",
        "file": "src/agents/ticket_triage.py",
        "owner": "Jyothish Boyina", "version": "2.0.0",
        "purpose": "Classify category, priority, multi-area with LLM reasoning",
        "tools": ["DB: Ticket", "LLM: Gemini Flash", "Cache: 30m TTL"],
        "llm": True, "model": "gemini-3.5-flash-lite",
        "retirement_date": None,
        "status": "active",
    },
    {
        "id": "AG-004", "name": "Policy Knowledge",
        "file": "src/agents/policy_knowledge.py",
        "owner": "Jyothish Boyina", "version": "2.0.0",
        "purpose": "Retrieve policies and synthesize cited answers",
        "tools": ["DB: Policy", "LLM: Gemini Flash", "Cache: 1h TTL"],
        "llm": True, "model": "gemini-3.5-flash-lite",
        "retirement_date": None,
        "status": "active",
    },
    {
        "id": "AG-005", "name": "Employee Info",
        "file": "src/agents/employee_info.py",
        "owner": "Jyothish Boyina", "version": "1.0.0",
        "purpose": "Check employee record completeness",
        "tools": ["DB: Employee"],
        "llm": False, "model": None,
        "retirement_date": None,
        "status": "active",
    },
    {
        "id": "AG-006", "name": "HR Resolution",
        "file": "src/agents/hr_resolution.py",
        "owner": "Jyothish Boyina", "version": "2.0.0",
        "purpose": "Handle leave, approval flagging, generate resolution responses",
        "tools": ["DB: Ticket, LeaveBalance", "LLM: Gemini Flash"],
        "llm": True, "model": "gemini-3.5-flash-lite",
        "retirement_date": None,
        "status": "active",
    },
    {
        "id": "AG-007", "name": "Payroll Support",
        "file": "src/agents/payroll_support.py",
        "owner": "Jyothish Boyina", "version": "1.0.0",
        "purpose": "Salary lookup with strict own-data-only access control",
        "tools": ["DB: PayrollRecord"],
        "llm": False, "model": None,
        "retirement_date": None,
        "status": "active",
    },
    {
        "id": "AG-008", "name": "Quality Validation",
        "file": "src/agents/quality_validation.py",
        "owner": "Jyothish Boyina", "version": "2.0.0",
        "purpose": "Validate agent outputs for failures, missing approvals, data leaks",
        "tools": ["DB: Ticket, Approval", "LLM: Gemini Flash"],
        "llm": True, "model": "gemini-3.5-flash-lite",
        "retirement_date": None,
        "status": "active",
    },
    {
        "id": "AG-009", "name": "Project Management",
        "file": "src/agents/project_management.py",
        "owner": "Jyothish Boyina", "version": "1.0.0",
        "purpose": "Report linked projects with milestone/task detail",
        "tools": ["DB: Project, Milestone, Task"],
        "llm": False, "model": None,
        "retirement_date": None,
        "status": "active",
    },
    {
        "id": "AG-010", "name": "Analytics",
        "file": "src/agents/analytics.py",
        "owner": "Jyothish Boyina", "version": "1.0.0",
        "purpose": "Aggregate stats by status/category/priority",
        "tools": ["DB: Ticket"],
        "llm": False, "model": None,
        "retirement_date": None,
        "status": "active",
    },
]


def get_agent_register() -> List[Dict[str, Any]]:
    # Returns the full list of registered agents with their ID, file, owner, tools, and LLM usage
    return AGENT_REGISTER


def get_agent_by_id(agent_id: str) -> Optional[Dict[str, Any]]:
    # Looks up a registered agent by its ID (e.g., "AG-001") and returns its metadata
    for a in AGENT_REGISTER:
        if a["id"] == agent_id:
            return a
    return None


# ═══════════════════════════════════════════════════════════════
# AR6 — Dry-Run Mode
# ═══════════════════════════════════════════════════════════════

def dry_run_ticket(case_id: str, caller_role: str = "employee") -> Dict[str, Any]:
    """Simulate the workflow without changing any records."""
    from src.agents.ticket_triage import TicketTriage
    from src.agents.ticket_orchestrator import TicketOrchestrator
    from src.hooks import pre_tool_check

    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        db.close()
        return {"error": "Ticket not found"}

    employee = db.query(Employee).filter(Employee.id == ticket.employee_id).first()
    db.close()

    triage_result = {
        "category": ticket.category,
        "priority": ticket.priority,
        "multi_area": ticket.multi_area,
    }

    orchestrator = TicketOrchestrator()
    db2 = SessionLocal()
    route_result = orchestrator.run(case_id, "dry-run", db2)
    db2.close()
    needed = route_result.get("result", {}).get("agents_needed", [])

    agent_plan = []
    for agent_name in needed:
        pre = pre_tool_check(
            tool_name=agent_name,
            case_id=case_id,
            run_id="dry-run",
            caller_employee_id=ticket.employee_id,
            caller_role=caller_role,
            target_employee_id=ticket.employee_id,
            category=ticket.category,
            priority=ticket.priority,
        )
        agent_plan.append({
            "agent": agent_name,
            "would_run": pre["allowed"],
            "blocked_reason": pre["reason"] if not pre["allowed"] else None,
        })

    needs_approval = ticket.category in ("salary", "leaving", "workplace_concern") and ticket.priority in ("high", "urgent")

    return {
        "mode": "dry_run",
        "case_id": case_id,
        "ticket": {
            "category": ticket.category,
            "priority": ticket.priority,
            "employee": ticket.employee_id,
            "country": employee.country if employee else "unknown",
        },
        "triage_prediction": triage_result,
        "agents_planned": agent_plan,
        "agents_count": len(agent_plan),
        "would_need_approval": needs_approval,
        "estimated_steps": 8 + len(agent_plan),
        "no_records_changed": True,
    }


# ═══════════════════════════════════════════════════════════════
# MT5 — Token Budget Enforcement
# ═══════════════════════════════════════════════════════════════

TOKEN_BUDGET_PER_TICKET = 2000
TOKEN_BUDGET_DAILY = 100000
_daily_tokens = {"date": "", "used": 0}


def check_token_budget(case_id: str, tokens_used: int) -> Dict[str, Any]:
    """Check if token usage is within budget."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if _daily_tokens["date"] != today:
        _daily_tokens["date"] = today
        _daily_tokens["used"] = 0

    _daily_tokens["used"] += tokens_used
    per_ticket_ok = tokens_used <= TOKEN_BUDGET_PER_TICKET
    daily_ok = _daily_tokens["used"] <= TOKEN_BUDGET_DAILY

    if not per_ticket_ok or not daily_ok:
        db = SessionLocal()
        db.add(AuditLog(
            case_id=case_id, run_id="budget",
            step="token_budget", actor="system",
            action="budget_warning" if per_ticket_ok else "budget_exceeded",
            details=json.dumps({
                "ticket_tokens": tokens_used,
                "ticket_limit": TOKEN_BUDGET_PER_TICKET,
                "daily_used": _daily_tokens["used"],
                "daily_limit": TOKEN_BUDGET_DAILY,
            }),
            timestamp=datetime.now(timezone.utc),
        ))
        db.commit()
        db.close()

    return {
        "ticket_tokens": tokens_used,
        "ticket_budget": TOKEN_BUDGET_PER_TICKET,
        "ticket_ok": per_ticket_ok,
        "daily_used": _daily_tokens["used"],
        "daily_budget": TOKEN_BUDGET_DAILY,
        "daily_ok": daily_ok,
        "within_budget": per_ticket_ok and daily_ok,
    }


def get_budget_status() -> Dict[str, Any]:
    # Returns the current day's token usage, remaining budget, and percentage consumed
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if _daily_tokens["date"] != today:
        return {"date": today, "used": 0, "limit": TOKEN_BUDGET_DAILY, "pct": 0}
    pct = round(_daily_tokens["used"] / TOKEN_BUDGET_DAILY * 100, 1)
    return {
        "date": today,
        "used": _daily_tokens["used"],
        "limit": TOKEN_BUDGET_DAILY,
        "remaining": TOKEN_BUDGET_DAILY - _daily_tokens["used"],
        "pct": pct,
    }


# ═══════════════════════════════════════════════════════════════
# OB6 — Failure Alerts
# ═══════════════════════════════════════════════════════════════

_alerts: List[Dict[str, Any]] = []

ALERT_THRESHOLDS = {
    "consecutive_failures": 3,
    "cost_spike_multiplier": 5.0,
    "error_rate_pct": 20,
}


def check_and_alert(case_id: str, result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Check workflow result for alert conditions. Returns alert if triggered."""
    alert = None

    if result.get("status") == "failed":
        recent_failures = sum(
            1 for a in _alerts[-10:]
            if a.get("type") == "agent_failure"
            and (datetime.now(timezone.utc) - datetime.fromisoformat(a["created_at"])).seconds < 3600
        )
        if recent_failures >= ALERT_THRESHOLDS["consecutive_failures"] - 1:
            alert = _create_alert(
                "consecutive_failures",
                f"{recent_failures + 1} failures in the last hour",
                case_id, "critical",
            )
        else:
            alert = _create_alert(
                "agent_failure",
                f"Workflow failed: {result.get('error', 'unknown')}",
                case_id, "warning",
            )

    cost = result.get("total_cost", 0)
    if cost > 0.01:
        alert = _create_alert(
            "cost_spike",
            f"High cost ticket: ${cost:.4f} (threshold: $0.01)",
            case_id, "warning",
        )

    tokens = result.get("total_tokens", 0)
    if tokens > TOKEN_BUDGET_PER_TICKET:
        alert = _create_alert(
            "token_budget_exceeded",
            f"Ticket used {tokens} tokens (budget: {TOKEN_BUDGET_PER_TICKET})",
            case_id, "warning",
        )

    return alert


def _create_alert(alert_type: str, message: str, case_id: str, severity: str) -> Dict[str, Any]:
    # Creates a new alert record, stores it in memory, and logs it to the audit trail
    alert = {
        "id": f"ALERT-{uuid.uuid4().hex[:8].upper()}",
        "type": alert_type,
        "severity": severity,
        "message": message,
        "case_id": case_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "acknowledged": False,
    }
    _alerts.append(alert)

    db = SessionLocal()
    db.add(AuditLog(
        case_id=case_id, run_id="alerting",
        step="alert", actor="system",
        action=f"alert_{severity}",
        details=json.dumps({"type": alert_type, "message": message}),
        timestamp=datetime.now(timezone.utc),
    ))
    db.commit()
    db.close()

    return alert


def get_alerts(unacknowledged_only: bool = True) -> List[Dict[str, Any]]:
    # Returns all alerts, optionally filtered to only unacknowledged ones
    if unacknowledged_only:
        return [a for a in _alerts if not a["acknowledged"]]
    return list(_alerts)


def acknowledge_alert(alert_id: str) -> bool:
    # Marks an alert as acknowledged so it no longer appears in unacknowledged listings
    for a in _alerts:
        if a["id"] == alert_id:
            a["acknowledged"] = True
            return True
    return False
