"""Agent 6 — HR Resolution: handles routine HR requests.
Uses Gemini Pro for natural-language resolution responses.
Rule-based approval checks are enforced in code, not by the model."""
from datetime import datetime, timezone
from src.database import AuditLog
from src.DatabaseModels import Ticket, LeaveBalance, Employee
from src.llm import call_gemini
from src.cache import cache_get, cache_set

AGENT_NAME = "HRResolutionAgent"
APPROVAL_CATEGORIES = {"salary", "leaving", "workplace_concern"}

RESOLUTION_SYSTEM = """You are an HR resolution agent for HireDesk.
You write clear, empathetic responses to employees about their HR requests.
Rules:
- Never promise pay changes, promotions, or employment decisions
- Never share another employee's data
- If the request needs human approval, explain what happens next
- Keep responses under 150 words
- Be professional and helpful"""


def run(case_id: str, run_id: str, db):
    # Handles HR requests: routes approval categories, processes leave, and generates resolution responses
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "failed",
                "result": {}, "error": "Ticket not found"}

    if ticket.category in APPROVAL_CATEGORIES:
        _log(db, case_id, run_id, "approval_required",
             f"Category '{ticket.category}' requires human approval")
        response = _generate_approval_response(ticket, case_id, run_id)
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "needs_approval",
                "result": {
                    "reason": f"Category '{ticket.category}' requires human approval",
                    "response": response["text"],
                    "method": response["method"],
                    "tokens": response.get("tokens", 0),
                    "cost": response.get("cost", 0.0),
                },
                "error": None}

    if ticket.category == "leave":
        return _handle_leave(case_id, run_id, ticket, db)

    if ticket.category in ("policy", "policy_question"):
        _log(db, case_id, run_id, "policy_routing",
             "Policy questions handled by PolicyKnowledgeAgent")
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "completed",
                "result": {"action": "routed_to_policy_agent"}, "error": None}

    # joining/access need HR action (IT setup, account provisioning)
    if ticket.category in ("joining", "access"):
        response = _generate_resolution(ticket, case_id, run_id)
        _log(db, case_id, run_id, "needs_review",
             f"Category '{ticket.category}' needs HR review and action")
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "needs_review",
                "result": {
                    "reason": f"Category '{ticket.category}' needs HR to review and take action",
                    "response": response["text"],
                    "method": response["method"],
                    "tokens": response.get("tokens", 0),
                    "cost": response.get("cost", 0.0),
                },
                "error": None}

    response = _generate_resolution(ticket, case_id, run_id)
    _log(db, case_id, run_id, "resolution",
         f"Resolved category '{ticket.category}' via {response['method']}")
    return {"agent": AGENT_NAME, "case_id": case_id, "status": "completed",
            "result": {
                "action": "resolved",
                "category": ticket.category,
                "response": response["text"],
                "method": response["method"],
                "tokens": response.get("tokens", 0),
                "cost": response.get("cost", 0.0),
            },
            "error": None}


def _handle_leave(case_id, run_id, ticket, db):
    # Checks employee's annual leave balance and determines if leave request can be approved
    balances = db.query(LeaveBalance).filter(
        LeaveBalance.employee_id == ticket.employee_id,
        LeaveBalance.leave_type == "annual"
    ).first()

    if not balances:
        _log(db, case_id, run_id, "leave_check", "No leave balance found")
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "failed",
                "result": {}, "error": "No leave balance record found"}

    can_approve = balances.balance > 0

    leave_data = {
        "leave_type": "annual",
        "balance": balances.balance,
        "used": balances.used,
        "entitlement": balances.entitlement,
        "year": balances.year,
        "can_approve": can_approve,
    }

    response = _generate_leave_response(ticket, leave_data, case_id, run_id)
    leave_data["response"] = response["text"]
    leave_data["method"] = response["method"]
    leave_data["tokens"] = response.get("tokens", 0)
    leave_data["cost"] = response.get("cost", 0.0)

    _log(db, case_id, run_id, "leave_check",
         f"balance={balances.balance} used={balances.used} can_approve={can_approve}")

    if not can_approve:
        status = "needs_approval"
    else:
        status = "needs_review"

    return {
        "agent": AGENT_NAME,
        "case_id": case_id,
        "status": status,
        "result": leave_data,
        "error": None,
    }


def _generate_approval_response(ticket, case_id, run_id):
    # Generates an LLM response explaining that the employee's request requires human approval
    cache_key_parts = ("approval", ticket.category, ticket.subject or "")
    cached = cache_get("hr_resolution", *cache_key_parts, case_id=case_id, run_id=run_id)
    if cached:
        return cached

    prompt = (
        f"An employee submitted a '{ticket.category}' request.\n"
        f"Subject: {ticket.subject}\n"
        f"This requires human approval before it can proceed.\n"
        f"Write a brief response to the employee explaining that their request "
        f"has been received and is being routed for approval."
    )
    result = _call_llm(prompt, case_id, run_id)
    cache_set("hr_resolution", result, *cache_key_parts, case_id=case_id, run_id=run_id)
    return result


def _generate_leave_response(ticket, leave_data, case_id, run_id):
    # Generates an LLM response about the employee's leave request including balance details
    cache_key_parts = ("leave", ticket.subject or "",
                       str(leave_data["balance"]), str(leave_data["can_approve"]))
    cached = cache_get("hr_resolution", *cache_key_parts, case_id=case_id, run_id=run_id)
    if cached:
        return cached

    prompt = (
        f"Employee leave request.\n"
        f"Subject: {ticket.subject}\n"
        f"Leave balance: {leave_data['balance']} days remaining "
        f"(used {leave_data['used']} of {leave_data['entitlement']} for {leave_data['year']})\n"
        f"Can approve: {leave_data['can_approve']}\n"
        f"Write a response to the employee about their leave request status."
    )
    result = _call_llm(prompt, case_id, run_id)
    cache_set("hr_resolution", result, *cache_key_parts, case_id=case_id, run_id=run_id)
    return result


def _generate_resolution(ticket, case_id, run_id):
    # Generates a general HR resolution response for non-leave, non-approval ticket categories
    cache_key_parts = ("resolution", ticket.category, ticket.subject or "",
                       (ticket.description or "")[:200])
    cached = cache_get("hr_resolution", *cache_key_parts, case_id=case_id, run_id=run_id)
    if cached:
        return cached

    prompt = (
        f"Employee HR request.\n"
        f"Category: {ticket.category}\n"
        f"Subject: {ticket.subject}\n"
        f"Description: {ticket.description or 'N/A'}\n"
        f"Write a helpful response acknowledging the request and explaining next steps."
    )
    result = _call_llm(prompt, case_id, run_id)
    cache_set("hr_resolution", result, *cache_key_parts, case_id=case_id, run_id=run_id)
    return result


def _call_llm(prompt, case_id, run_id):
    # Sends a prompt to Gemini LLM with the HR resolution system instruction and returns the response
    llm_result = call_gemini(
        prompt,
        model_tier="pro",
        system_instruction=RESOLUTION_SYSTEM,
        case_id=case_id,
        run_id=run_id,
        agent_name=AGENT_NAME,
        max_output_tokens=300,
    )
    if llm_result["text"] and not llm_result["error"]:
        return {
            "text": llm_result["text"],
            "method": "gemini-3.5-flash-lite",
            "tokens": llm_result["total_tokens"],
            "cost": llm_result["cost_estimate"],
        }
    return {"text": "Your request has been received and is being processed.", "method": "rule-based-fallback"}


def _log(db, case_id, run_id, action, details):
    # Writes an audit log entry for the HR Resolution Agent
    db.add(AuditLog(case_id=case_id, run_id=run_id, step=AGENT_NAME,
                     actor="agent", action=action, details=details,
                     timestamp=datetime.now(timezone.utc)))
    db.commit()
