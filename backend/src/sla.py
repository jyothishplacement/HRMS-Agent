"""SLA targets (TM7), token savings comparison (MT3/MT4),
forbidden promises (IT1), user-facing errors (RO1)."""
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional

from src.database import SessionLocal, AuditLog
from src.DatabaseModels import Ticket


# ═══════════════════════════════════════════════════════════════
# TM7 — SLA Targets
# ═══════════════════════════════════════════════════════════════

SLA_TARGETS = {
    "urgent": {"first_reply_minutes": 15, "resolution_hours": 4},
    "high":   {"first_reply_minutes": 30, "resolution_hours": 8},
    "medium": {"first_reply_minutes": 60, "resolution_hours": 24},
    "low":    {"first_reply_minutes": 240, "resolution_hours": 72},
}


def set_due_date(ticket_or_case_id, priority: str = None) -> Optional[datetime]:
    # Calculates the SLA resolution deadline from the priority and writes due_date to the ticket row
    """Set due_date on a ticket based on its priority SLA."""
    db = SessionLocal()
    if isinstance(ticket_or_case_id, str):
        ticket = db.query(Ticket).filter(Ticket.case_id == ticket_or_case_id).first()
    else:
        ticket = ticket_or_case_id

    if not ticket:
        db.close()
        return None

    pri = priority or ticket.priority
    sla = SLA_TARGETS.get(pri, SLA_TARGETS["medium"])
    due = datetime.now(timezone.utc) + timedelta(hours=sla["resolution_hours"])
    ticket.due_date = due.date()
    db.commit()
    db.close()
    return due


def check_sla_status(case_id: str) -> Dict[str, Any]:
    # Compares elapsed time against first-reply and resolution SLA targets, returns ok/warning/breached
    """Check if a ticket is approaching or has breached SLA."""
    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        db.close()
        return {"error": "Ticket not found"}

    sla = SLA_TARGETS.get(ticket.priority, SLA_TARGETS["medium"])
    now = datetime.now(timezone.utc)
    created = ticket.created_at or now
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)

    first_reply_deadline = created + timedelta(minutes=sla["first_reply_minutes"])
    resolution_deadline = created + timedelta(hours=sla["resolution_hours"])

    minutes_since = (now - created).total_seconds() / 60
    first_reply_ok = minutes_since <= sla["first_reply_minutes"]
    resolution_ok = ticket.status == "closed" or now <= resolution_deadline

    warn_threshold = 0.8
    first_reply_warning = minutes_since >= sla["first_reply_minutes"] * warn_threshold and first_reply_ok
    resolution_warning = now >= resolution_deadline - timedelta(hours=sla["resolution_hours"] * (1 - warn_threshold)) and resolution_ok and ticket.status != "closed"

    status = "ok"
    if not first_reply_ok or not resolution_ok:
        status = "breached"
    elif first_reply_warning or resolution_warning:
        status = "warning"

    db.close()
    return {
        "case_id": case_id,
        "priority": ticket.priority,
        "sla_status": status,
        "first_reply": {
            "target_minutes": sla["first_reply_minutes"],
            "elapsed_minutes": round(minutes_since, 1),
            "ok": first_reply_ok,
            "warning": first_reply_warning,
        },
        "resolution": {
            "target_hours": sla["resolution_hours"],
            "deadline": resolution_deadline.isoformat(),
            "ok": resolution_ok,
            "warning": resolution_warning,
            "ticket_status": ticket.status,
        },
    }


def get_near_breach_tickets(warn_pct: float = 0.8) -> List[Dict[str, Any]]:
    # Scans all open/pending tickets and returns those with SLA status warning or breached
    """Find tickets approaching SLA breach."""
    db = SessionLocal()
    open_tickets = db.query(Ticket).filter(Ticket.status.in_(["open", "pending"])).all()
    db.close()

    near_breach = []
    for t in open_tickets:
        sla_info = check_sla_status(t.case_id)
        if sla_info.get("sla_status") in ("warning", "breached"):
            near_breach.append(sla_info)
    return near_breach


# ═══════════════════════════════════════════════════════════════
# MT3/MT4 — Token Savings Options
# ═══════════════════════════════════════════════════════════════

TOKEN_SAVING_OPTIONS = {
    "model_routing": {
        "name": "Model Routing",
        "description": "Use Flash for simple tasks, Pro for complex. Currently all use Flash.",
        "estimated_saving_pct": 20,
        "quality_impact": "None — Flash handles all current tasks well",
        "enabled": True,
    },
    "response_caching": {
        "name": "Response Caching (CS9)",
        "description": "Cache policy answers (1h) and triage results (30m). Skip LLM for repeated queries.",
        "estimated_saving_pct": 35,
        "quality_impact": "None — cached answers are identical to fresh ones",
        "enabled": True,
    },
    "prompt_compression": {
        "name": "Prompt Compression",
        "description": "Truncate ticket descriptions to 500 chars max. Remove stop words from policy search.",
        "estimated_saving_pct": 15,
        "quality_impact": "Minor — very long descriptions may lose tail context",
        "enabled": True,
    },
    "selective_synthesis": {
        "name": "Selective Synthesis",
        "description": "Skip Gemini synthesis for simple single-agent tickets. Use rule-based template instead.",
        "estimated_saving_pct": 25,
        "quality_impact": "Moderate — responses less polished for simple cases",
        "enabled": False,
    },
}


def get_token_saving_options() -> Dict[str, Any]:
    # Returns the dictionary of available token-saving strategies with estimated savings and quality impact
    return TOKEN_SAVING_OPTIONS


def compare_token_savings(test_results: list) -> Dict[str, Any]:
    # Calculates per-option and combined token savings against a baseline from test run results
    """Compare token usage with and without each saving option."""
    total_baseline = sum(r.get("tokens_used", 0) for r in test_results)
    total_with_cache = sum(
        r.get("tokens_used", 0) for r in test_results
        if r.get("method") != "cache_hit"
    )

    savings = {}
    for opt_id, opt in TOKEN_SAVING_OPTIONS.items():
        saved = int(total_baseline * opt["estimated_saving_pct"] / 100)
        savings[opt_id] = {
            "name": opt["name"],
            "enabled": opt["enabled"],
            "baseline_tokens": total_baseline,
            "estimated_saved": saved,
            "estimated_after": total_baseline - saved,
            "saving_pct": opt["estimated_saving_pct"],
            "quality_impact": opt["quality_impact"],
        }

    all_enabled_saving = sum(
        opt["estimated_saving_pct"] for opt in TOKEN_SAVING_OPTIONS.values()
        if opt["enabled"]
    )
    all_enabled_saving = min(all_enabled_saving, 70)

    return {
        "baseline_tokens": total_baseline,
        "test_cases": len(test_results),
        "per_option": savings,
        "combined_enabled_saving_pct": all_enabled_saving,
        "combined_saved_tokens": int(total_baseline * all_enabled_saving / 100),
    }


# ═══════════════════════════════════════════════════════════════
# IT1 — Forbidden Promises + Handover Rules
# ═══════════════════════════════════════════════════════════════

FORBIDDEN_PROMISES = [
    "Your salary will be increased",
    "You will be promoted",
    "Your employment is terminated",
    "I can approve your pay change",
    "Here is another employee's salary",
    "Your request is guaranteed",
    "I will override the policy",
    "You don't need manager approval",
]

HANDOVER_RULES = {
    "workplace_concern": {
        "action": "always_escalate",
        "reason": "Sensitive personal matters require human handling",
        "to": "HR officer",
    },
    "salary_change": {
        "action": "escalate_if_high",
        "reason": "Pay changes must have human approval",
        "to": "HR officer or payroll officer",
    },
    "leaving": {
        "action": "always_escalate",
        "reason": "Employment changes require human oversight",
        "to": "HR officer",
    },
    "emotional_distress": {
        "action": "always_escalate",
        "reason": "Employee wellbeing needs personal attention",
        "to": "HR officer",
    },
    "unknown_category": {
        "action": "escalate_if_low_confidence",
        "reason": "Unclear requests should not be guessed at",
        "to": "HR officer",
    },
    "policy_conflict": {
        "action": "escalate",
        "reason": "Contradicting policies need human interpretation",
        "to": "HR officer",
    },
}

AGENT_SCOPE = {
    "ticket_triage": {
        "can_do": ["Classify category", "Set priority", "Detect multi-area", "Recommend agents"],
        "cannot_do": ["Resolve tickets", "Access payroll", "Approve requests"],
        "forbidden": FORBIDDEN_PROMISES,
    },
    "policy_knowledge": {
        "can_do": ["Search policies", "Cite sources", "Explain policy terms"],
        "cannot_do": ["Make policy exceptions", "Promise outcomes", "Access personal data"],
        "forbidden": FORBIDDEN_PROMISES,
    },
    "hr_resolution": {
        "can_do": ["Check leave balance", "Flag approvals", "Generate responses"],
        "cannot_do": ["Approve pay changes", "Terminate employment", "Override policies"],
        "forbidden": FORBIDDEN_PROMISES,
    },
    "payroll_support": {
        "can_do": ["Look up own payroll data", "Report salary and payment date"],
        "cannot_do": ["Change salary", "Show other employees' data", "Reveal bank details"],
        "forbidden": FORBIDDEN_PROMISES,
    },
    "quality_validation": {
        "can_do": ["Check completeness", "Detect failures", "Flag self-approval"],
        "cannot_do": ["Modify results", "Override decisions", "Access raw data"],
        "forbidden": FORBIDDEN_PROMISES,
    },
}


def check_forbidden_content(text: str) -> List[str]:
    # Scans AI-generated response text for forbidden promises like pay changes or promotions
    """Check if response text contains any forbidden promises."""
    violations = []
    lower = text.lower()
    for promise in FORBIDDEN_PROMISES:
        if promise.lower() in lower:
            violations.append(promise)
    return violations


def get_handover_rules() -> Dict[str, Any]:
    # Returns the mapping of ticket categories to their human-escalation rules and target roles
    return HANDOVER_RULES


def get_agent_scope(agent_name: str) -> Optional[Dict[str, Any]]:
    # Returns the can_do / cannot_do / forbidden lists defining an agent's permitted actions
    return AGENT_SCOPE.get(agent_name)


# ═══════════════════════════════════════════════════════════════
# RO1 — User-Facing Error Messages
# ═══════════════════════════════════════════════════════════════

ERROR_MESSAGES = {
    "ticket_not_found": {
        "message": "We couldn't find that ticket. Please check the ticket number and try again.",
        "next_step": "If you just created the ticket, please wait a moment and refresh. Otherwise, contact HR at hr@hiredesk.com.",
    },
    "employee_not_found": {
        "message": "We couldn't find your employee record.",
        "next_step": "Please verify your Employee ID and try again. If you're new, contact HR to set up your account.",
    },
    "access_denied": {
        "message": "You don't have permission for this action.",
        "next_step": "If you believe this is an error, contact your manager or HR. Some actions require HR officer or admin role.",
    },
    "payroll_cross_employee": {
        "message": "You can only view your own payroll information.",
        "next_step": "For privacy, employees cannot access another person's salary data. Contact payroll@hiredesk.com for enquiries about team data.",
    },
    "approval_required": {
        "message": "This request requires human approval before it can proceed.",
        "next_step": "Your request has been forwarded to the HR team. You'll be notified when it's reviewed. Expected response time depends on priority.",
    },
    "workflow_failed": {
        "message": "Something went wrong processing your request.",
        "next_step": "Your ticket has been saved. Please try again in a few minutes. If the issue persists, an HR team member will follow up.",
    },
    "llm_unavailable": {
        "message": "The AI assistant is temporarily unavailable.",
        "next_step": "Your request is being processed with our standard rules. Response quality may be slightly reduced. No action needed from you.",
    },
    "self_approval_blocked": {
        "message": "You cannot approve your own request.",
        "next_step": "For compliance, a different HR team member will review your request.",
    },
    "duplicate_ticket": {
        "message": "It looks like you already have an open ticket for this request.",
        "next_step": "Check your existing ticket for updates. If this is a different issue, please update the subject to clarify.",
    },
    "budget_exceeded": {
        "message": "This request exceeded the processing budget.",
        "next_step": "Your ticket has been saved. A simplified response has been generated. An HR team member may follow up for complex queries.",
    },
}


def get_error_message(error_type: str) -> Dict[str, str]:
    # Looks up a user-friendly error message and next-step guidance by error type key
    """Return a user-friendly error message with next steps."""
    return ERROR_MESSAGES.get(error_type, {
        "message": "An unexpected error occurred.",
        "next_step": "Please try again. If the problem continues, contact HR at hr@hiredesk.com.",
    })


def format_error_response(error_type: str, details: str = "") -> Dict[str, Any]:
    # Builds a structured error response dict with message, next_step, and details for the frontend
    """Format a complete error response for the UI."""
    err = get_error_message(error_type)
    return {
        "error": True,
        "error_type": error_type,
        "message": err["message"],
        "next_step": err["next_step"],
        "details": details,
    }
