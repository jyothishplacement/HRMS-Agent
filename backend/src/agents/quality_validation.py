"""Agent 8 — Quality Validation: checks accuracy, completeness, permissions.
Uses Gemini Flash for a validation summary alongside rule-based checks."""
from datetime import datetime, timezone
from src.database import AuditLog
from src.DatabaseModels import Ticket, Approval
from src.llm import call_gemini
from src.cache import cache_get, cache_set

AGENT_NAME = "QualityValidationAgent"
APPROVAL_CATEGORIES = {"salary", "leaving", "workplace_concern"}

VALIDATION_SYSTEM = """You are a quality validation agent for HireDesk HR system.
Review the agent results and produce a brief validation summary.
Check for: completeness, accuracy, missing approvals, and any policy violations.
Keep the summary under 100 words."""


def run(case_id: str, run_id: str, db, agent_results: list = None):
    # Validates all subagent outputs for failures, missing approvals, data leaks, and self-approval
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "failed",
                "result": {}, "error": "Ticket not found"}

    agent_results = agent_results or []
    issues = []

    for r in agent_results:
        if r.get("status") == "failed":
            issues.append(f"Agent {r.get('agent')} failed: {r.get('error')}")

    if not agent_results:
        issues.append("No agent results to validate")

    if _needs_approval(ticket) and not _has_approval(case_id, db):
        needs_any = any(r.get("status") == "needs_approval" for r in agent_results)
        if not needs_any:
            issues.append(f"Category '{ticket.category}' requires approval but no agent flagged it")

    if _is_self_approval(ticket, case_id, db):
        issues.append("Self-approval detected: employee cannot approve their own case")

    for r in agent_results:
        result_data = r.get("result", {})
        if "employee_id" in result_data and result_data["employee_id"] != ticket.employee_id:
            if r.get("agent") != "AnalyticsAgent":
                issues.append(f"Cross-employee data leak in {r.get('agent')}")

    if issues:
        verdict = "not_permitted" if any("self-approval" in i or "leak" in i for i in issues) else "incomplete"
    else:
        verdict = "valid"

    summary = _generate_summary(ticket, agent_results, issues, verdict, case_id, run_id)

    _log(db, case_id, run_id, "validation",
         f"verdict={verdict} issues={len(issues)} method={summary.get('method', 'unknown')}")

    return {
        "agent": AGENT_NAME,
        "case_id": case_id,
        "status": verdict,
        "result": {
            "verdict": verdict,
            "issues": issues,
            "agents_checked": len(agent_results),
            "summary": summary.get("text", ""),
            "method": summary.get("method", ""),
            "tokens": summary.get("tokens", 0),
            "cost": summary.get("cost", 0.0),
        },
        "error": None,
    }


def _generate_summary(ticket, agent_results, issues, verdict, case_id, run_id):
    # Generates a validation summary using Gemini LLM or falls back to a rule-based message
    agents_summary = []
    for r in agent_results:
        agents_summary.append(f"- {r.get('agent', 'unknown')}: status={r.get('status', '?')}")

    agent_statuses = "|".join(f"{r.get('agent','?')}:{r.get('status','?')}" for r in agent_results)
    cache_key_parts = (ticket.category, verdict, str(len(issues)), agent_statuses)
    cached = cache_get("quality_validation", *cache_key_parts, case_id=case_id, run_id=run_id)
    if cached:
        cached["method"] = "cache_hit"
        cached["tokens"] = 0
        cached["cost"] = 0.0
        return cached

    prompt = (
        f"Case: {ticket.case_id} ({ticket.category}, {ticket.priority})\n"
        f"Verdict: {verdict}\n"
        f"Issues found: {len(issues)}\n"
        f"{'Issues: ' + '; '.join(issues) if issues else 'No issues.'}\n"
        f"Agent results:\n" + "\n".join(agents_summary) + "\n\n"
        f"Write a brief quality validation summary."
    )

    llm_result = call_gemini(
        prompt,
        model_tier="flash",
        system_instruction=VALIDATION_SYSTEM,
        case_id=case_id,
        run_id=run_id,
        agent_name=AGENT_NAME,
        max_output_tokens=200,
    )

    if llm_result["text"] and not llm_result["error"]:
        result = {
            "text": llm_result["text"],
            "method": "gemini-3.5-flash-lite",
            "tokens": llm_result["total_tokens"],
            "cost": llm_result["cost_estimate"],
        }
        cache_set("quality_validation", result, *cache_key_parts, case_id=case_id, run_id=run_id)
        return result

    return {"text": f"Validation {verdict}: {len(issues)} issues found.", "method": "rule-based-fallback"}


def _needs_approval(ticket):
    # Returns True if the ticket's category or priority requires human approval
    return ticket.category in APPROVAL_CATEGORIES or ticket.priority in ("high", "urgent")


def _has_approval(case_id, db):
    # Checks if a ticket already has an approved approval record in the database
    return db.query(Approval).filter(
        Approval.case_id == case_id, Approval.status == "approved").first() is not None


def _is_self_approval(ticket, case_id, db):
    # Detects if the ticket's employee is the same person who approved it (AR1 violation)
    approval = db.query(Approval).filter(Approval.case_id == case_id).first()
    if approval and approval.approver == ticket.employee_id:
        return True
    return False


def _log(db, case_id, run_id, action, details):
    # Writes an audit log entry for the Quality Validation Agent
    db.add(AuditLog(case_id=case_id, run_id=run_id, step=AGENT_NAME,
                     actor="agent", action=action, details=details,
                     timestamp=datetime.now(timezone.utc)))
    db.commit()
