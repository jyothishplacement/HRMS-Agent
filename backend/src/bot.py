"""HireDesk Chat Bot — primary conversational interface for all HR operations.

Handles: ticket CRUD, approvals, challenges, status checks, policy Q&A,
leave/payroll lookups, agent activity, and human escalation.
Routes through Gemini intent detection + 9-agent pipeline."""
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Dict, Any

from src.llm import call_gemini_json, call_gemini
from src.database import SessionLocal, AuditLog
from src.DatabaseModels import Ticket, Employee, Policy, LeaveBalance, PayrollRecord, Approval
from src.operations import sanitize_input, detect_duplicate, notify
from src.cache import cache_get, cache_set

# ═══════════════════════════════════════════════════════
# System prompts
# ═══════════════════════════════════════════════════════

INTENT_SYSTEM = """You are the intent classifier for HireDesk, an AI-powered HR management system.
You must understand ANY natural language input — formal, casual, misspelled, vague, or indirect.

The employee's ID and role are given. Roles: employee, manager, hr_officer, payroll_officer, admin.
Only hr_officer, payroll_officer, admin, and manager can approve/reject/send_back/reassign/close tickets.

INTENTS (pick the best match):
- "greeting" — hello, hi, hey, good morning, thanks, what can you do, help
- "create_ticket" — any new request, complaint, issue, or action that needs HR processing (leave request, salary concern, access issue, onboarding, offboarding, workplace problem, etc.)
- "check_status" — asking about a specific ticket, what happened, any updates, where is my request
- "list_tickets" — show my tickets, what's pending, open tickets, all tickets, my cases
- "approve_ticket" — approve, accept, grant, looks good, go ahead (only if role allows)
- "reject_ticket" — reject, deny, decline, not approved, no (only if role allows)
- "send_back_ticket" — send back, needs more info, return, incomplete (only if role allows)
- "challenge_ticket" — disagree, unfair, challenge, dispute, contest, wrong decision, appeal
- "close_ticket" — close, resolve, mark done, complete (only if role allows)
- "reopen_ticket" — reopen, open again, not resolved, still have issue
- "escalate_ticket" — make urgent, escalate, bump priority, this is critical
- "reassign_ticket" — reassign, transfer, give to, assign to someone else (only if role allows)
- "agent_activity" — what agents did, who handled, agent history, what happened behind the scenes
- "policy_question" — any question about company rules, policies, guidelines, remote work, benefits, HR procedures
- "leave_balance" — how many days left, leave balance, remaining leave, vacation days
- "payroll_info" — salary, pay, compensation, payslip, payment date
- "escalate_human" — talk to a person, speak to HR, need human help, this is sensitive, harassment, bullying
- "general_question" — anything else that doesn't fit above

EXTRACTION RULES:
- ticket_id: extract any HRT-XXXXXXXX-XXXXXX pattern. If user says "latest", "last ticket", "my ticket", "that one", set to empty string (system resolves it).
- category: for create_ticket, infer from context: salary/leave/policy/joining/leaving/access/policy_question/workplace_concern
- priority: for create_ticket, infer from urgency: "urgent"/"asap"/"emergency" → urgent, "important" → high, default medium, "minor"/"low priority" → low
- reason: for approve/reject/send_back/challenge, extract the reason or use the full message
- assign_to: for reassign, extract the employee ID (like E003, HR001, M001)
- query: the core question or request in the user's own words
- confidence: 0.0 to 1.0

If the user's role cannot perform the requested action (e.g., employee trying to approve), still classify the intent correctly — the handler will explain the permission error.

Return ONLY valid JSON, no markdown."""

RESPONSE_SYSTEM = """You are HireDesk's AI HR assistant chatbot.
Rules:
- Be professional, friendly, and concise (under 150 words)
- Never promise pay changes, promotions, or employment decisions
- Never share another employee's data
- Cite policy names and versions when answering policy questions
- If unsure, say you'll connect them with an HR person
- Always tell the employee what happens next"""

ADMIN_ROLES = {"hr_officer", "payroll_officer", "admin", "manager"}


def chat(
    message: str,
    employee_id: str,
    role: str = "employee",
    conversation_history: list = None,
) -> Dict[str, Any]:
    # Main chatbot entry point: classifies intent via Gemini LLM and dispatches to the matching handler
    conversation_history = conversation_history or []

    san = sanitize_input(message, "chat_message")
    if san["injection_detected"]:
        _log(employee_id, "bot", "injection_detected", f"message={message[:100]}")

    intent_result = _classify_intent(message, employee_id, role)
    intent = intent_result.get("intent", "general_question")
    confidence = intent_result.get("confidence", 0.5)

    handler = INTENT_HANDLERS.get(intent, _handle_general)
    response = handler(
        message=message,
        employee_id=employee_id,
        role=role,
        intent_data=intent_result,
        history=conversation_history,
    )

    response["intent"] = intent
    response["confidence"] = confidence

    _log(employee_id, "bot", f"chat_{intent}",
         f"role={role} confidence={confidence} response_len={len(response.get('text', ''))}")

    return response


# ═══════════════════════════════════════════════════════
# Intent classification
# ═══════════════════════════════════════════════════════

def _classify_intent(message: str, employee_id: str, role: str) -> dict:
    # Sends the user message to Gemini LLM for intent classification, with caching for repeated queries
    normalized = message.strip().lower()
    cache_key_parts = (normalized[:200], role)
    cached = cache_get("bot_intent", *cache_key_parts, case_id="BOT", run_id="bot-intent")
    if cached:
        cached["ticket_id"] = _extract_ticket_id(message)
        return cached

    result = call_gemini_json(
        f"Employee {employee_id} (role: {role}) says: {message}",
        model_tier="flash",
        system_instruction=INTENT_SYSTEM,
        case_id="BOT",
        run_id="bot-intent",
        agent_name="bot_intent",
        temperature=0.1,
        max_output_tokens=256,
    )
    if result["parsed"]:
        parsed = result["parsed"]
        if "ticket_id" not in parsed:
            parsed["ticket_id"] = _extract_ticket_id(message)
        if "intent" not in parsed:
            parsed["intent"] = "general_question"
        if "confidence" not in parsed:
            parsed["confidence"] = 0.7
        cache_set("bot_intent", parsed, *cache_key_parts, case_id="BOT", run_id="bot-intent")
        return parsed

    return {"intent": "general_question", "query": message, "confidence": 0.3}


def _extract_ticket_id(msg: str) -> str:
    # Extracts a HRT-YYYYMMDD-XXXXXX ticket ID from the user's message using regex
    match = re.search(r"HRT-\d{8}-[A-Z0-9]{6}", msg, re.IGNORECASE)
    return match.group(0).upper() if match else ""


def _resolve_ticket(ticket_id: str, employee_id: str, role: str):
    """Find a ticket by ID or get latest for the user."""
    db = SessionLocal()
    if ticket_id:
        ticket = db.query(Ticket).filter(Ticket.case_id == ticket_id).first()
    else:
        if role in ADMIN_ROLES:
            ticket = db.query(Ticket).order_by(Ticket.created_at.desc()).first()
        else:
            ticket = db.query(Ticket).filter(
                Ticket.employee_id == employee_id
            ).order_by(Ticket.created_at.desc()).first()
    return db, ticket


# ═══════════════════════════════════════════════════════
# Intent Handlers
# ═══════════════════════════════════════════════════════

def _handle_greeting(message, employee_id, role, intent_data, history):
    # Returns a role-aware welcome message listing available capabilities and quick-reply suggestions
    db = SessionLocal()
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    name = emp.name.split()[0] if emp and emp.name else employee_id
    db.close()

    base = (f"Hello {name}! I'm your HireDesk AI assistant.\n\n"
            f"I can help you with:\n"
            f"- **Raise a ticket** — leave, salary, policy, access requests\n"
            f"- **Check status** — \"show my tickets\" or give a ticket ID\n"
            f"- **Policy questions** — ask about any HR policy\n"
            f"- **Leave balance** — check remaining days\n"
            f"- **Payroll info** — view your salary details\n"
            f"- **Talk to HR** — escalate to a human\n")

    if role in ADMIN_ROLES:
        base += (f"\nAs **{role.replace('_', ' ')}**, you can also:\n"
                 f"- **Approve / Reject / Send back** a ticket\n"
                 f"- **List pending tickets** awaiting approval\n"
                 f"- **Reassign** tickets to another HR user\n"
                 f"- **View agent activity** for any ticket\n"
                 f"- **Close / Reopen** tickets\n")

    base += "\nWhat can I help you with?"
    suggestions = ["Show my tickets", "Check leave balance", "What's the leave policy?"]
    if role in ADMIN_ROLES:
        suggestions = ["Show pending tickets", "Show all tickets"] + suggestions

    return {"text": base, "actions": suggestions, "agent": "bot"}


def _handle_list_tickets(message, employee_id, role, intent_data, history):
    # Lists tickets filtered by role: own tickets for employees, pending/all for HR/admin
    db = SessionLocal()
    msg = message.lower()

    if role in ADMIN_ROLES and any(w in msg for w in ["pending", "approval", "awaiting"]):
        tickets = db.query(Ticket).filter(Ticket.status == "pending").order_by(Ticket.created_at.desc()).all()
        label = "pending approval"
    elif role in ADMIN_ROLES and any(w in msg for w in ["all", "every"]):
        tickets = db.query(Ticket).order_by(Ticket.created_at.desc()).all()
        label = "all"
    else:
        tickets = db.query(Ticket).filter(
            Ticket.employee_id == employee_id
        ).order_by(Ticket.created_at.desc()).all()
        label = "your"
    db.close()

    if not tickets:
        return {"text": f"No {label} tickets found.", "agent": "bot_list"}

    lines = [f"**{len(tickets)} {label} ticket(s):**\n"]
    for t in tickets[:10]:
        lines.append(f"- **{t.case_id}** — {t.subject or 'No subject'} [{t.status}] ({t.priority})")

    if len(tickets) > 10:
        lines.append(f"\n...and {len(tickets) - 10} more.")

    if role in ADMIN_ROLES and any(t.status == "pending" for t in tickets):
        lines.append("\nSay **approve HRT-...** or **reject HRT-...** to take action.")

    return {"text": "\n".join(lines), "agent": "bot_list"}


def _run_workflow_background(case_id, employee_id):
    # Runs the 9-agent workflow in a background thread so the chat response returns immediately
    import threading
    def _worker():
        try:
            from src.workflow import run_ticket_workflow
            result = run_ticket_workflow(case_id)
            status = result.get("status", "unknown")
            needs_approval = result.get("needs_approval", False)
            final_response = result.get("final_response", "")
            db = SessionLocal()
            ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
            if ticket:
                if final_response:
                    ticket.response = final_response
                elif not ticket.response:
                    ticket.response = "Your request has been received and is being reviewed by our HR team."
                if status == "failed":
                    if not ticket.response or ticket.response == "":
                        ticket.response = "Your request has been received. Our HR team will follow up with you."
                elif needs_approval:
                    ticket.status = "pending"
                elif status == "closed":
                    ticket.status = "closed"
                db.commit()
            db.close()
            _log(employee_id, "bot", "workflow_complete", f"case={case_id} status={status} has_response={bool(final_response)}")
        except Exception as e:
            try:
                db = SessionLocal()
                ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
                if ticket and not ticket.response:
                    ticket.response = "Your request has been received. Our HR team will follow up with you."
                db.commit()
                db.close()
            except Exception:
                pass
            _log(employee_id, "bot", "workflow_bg_error", f"case={case_id} error={str(e)[:200]}")
    t = threading.Thread(target=_worker, daemon=False)
    t.start()


def _handle_create_ticket(message, employee_id, role, intent_data, history):
    # Creates a new ticket, launches the 9-agent workflow in background, and responds immediately
    category = intent_data.get("category", "policy_question")
    priority = intent_data.get("priority", "medium")
    query = intent_data.get("query", message)

    dup = detect_duplicate(employee_id, query, message)
    if dup:
        return {
            "text": f"I found a similar open ticket (**{dup['duplicate_of']}**). Want me to check its status instead, or create a new one?",
            "duplicate_of": dup["duplicate_of"],
            "actions": ["check status", "create anyway"],
            "agent": "bot_duplicate_check",
        }

    case_id = f"HRT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    db = SessionLocal()
    ticket = Ticket(
        case_id=case_id, employee_id=employee_id,
        category=category, priority=priority, channel="chat",
        subject=query[:100], description=message,
        status="open", multi_area=False,
        history=[{"action": "created", "channel": "chat_bot", "at": datetime.now(timezone.utc).isoformat()}],
    )
    db.add(ticket)
    db.commit()
    db.close()

    # Look up the likely approver before launching the workflow (fast DB query)
    assignee_line = ""
    try:
        from src.agents.ticket_orchestrator import _find_approver, CATEGORY_APPROVER_ROLE
        _db = SessionLocal()
        _emp = _db.query(Employee).filter(Employee.id == employee_id).first()
        approver_id, approver_role, approver_name = _find_approver(_emp, category, _db)
        if approver_id:
            ticket_obj = _db.query(Ticket).filter(Ticket.case_id == case_id).first()
            if ticket_obj:
                ticket_obj.owner = approver_id
                _db.commit()
            role_label = (approver_role or "").replace("_", " ").title()
            assignee_line = f"It has been assigned to **{approver_name}** ({role_label}) for review.\n"
        _db.close()
    except Exception:
        pass

    _run_workflow_background(case_id, employee_id)

    category_label = category.replace("_", " ")
    if category in ("salary", "leaving", "workplace_concern"):
        status_line = f"**Status:** Open — requires approval\n{assignee_line}"
    elif category in ("leave",):
        status_line = f"**Status:** Open — pending manager review\n{assignee_line}"
    elif category in ("policy", "policy_question"):
        status_line = "**Status:** Open — being reviewed by our AI agents"
    else:
        status_line = f"**Status:** Open — being processed\n{assignee_line}" if assignee_line else "**Status:** Open — being processed"

    text = (f"Ticket **{case_id}** has been created for your **{category_label}** request.\n\n"
            f"Our AI agents are now processing your request in the background. "
            f"This usually takes a few moments.\n\n"
            f"{status_line}\n"
            f"Say **check status {case_id}** to see the full result once it's ready.")

    return {
        "text": text, "ticket_id": case_id, "status": "open",
        "agents_used": [], "needs_approval": False,
        "tokens": 0, "agent": "workflow_pipeline",
        "actions": [f"check status {case_id}", "show my tickets"],
    }


def _handle_check_status(message, employee_id, role, intent_data, history):
    # Retrieves and displays detailed ticket info including status, owner, history, and agent response
    tid = intent_data.get("ticket_id", "")
    db, ticket = _resolve_ticket(tid, employee_id, role)

    if not ticket:
        db.close()
        return {"text": "I couldn't find that ticket. Say **show my tickets** to see your list, or give me a ticket ID.", "agent": "bot"}

    if ticket.employee_id != employee_id and role == "employee":
        db.close()
        return {"text": "You can only view your own tickets.", "agent": "bot_rbac"}

    hist = ticket.history or []
    last = hist[-1] if hist else {}
    response_text = ticket.response or ""

    text = (f"**Ticket {ticket.case_id}**\n\n"
            f"- **Subject:** {ticket.subject}\n"
            f"- **Category:** {ticket.category}\n"
            f"- **Priority:** {ticket.priority}\n"
            f"- **Status:** {ticket.status}\n"
            f"- **Owner:** {ticket.owner or 'Unassigned'}\n"
            f"- **Created:** {str(ticket.created_at)[:19]}\n")

    if last:
        text += f"- **Last action:** {last.get('action', '?')} at {last.get('at', '?')[:19]}\n"

    if response_text:
        text += f"\n**Agent Response:**\n{response_text}\n"

    if ticket.status == "pending":
        text += "\nThis ticket is awaiting HR approval."
        if role in ADMIN_ROLES and ticket.employee_id != employee_id:
            text += f"\nSay **approve {ticket.case_id}** or **reject {ticket.case_id}** to take action."
    elif ticket.status == "closed":
        text += "\nThis ticket is resolved."
        if ticket.employee_id == employee_id:
            text += f" Say **challenge {ticket.case_id}** if you disagree."

    db.close()
    return {"text": text, "ticket_id": ticket.case_id, "status": ticket.status, "agent": "bot_status"}


# ═══════════════════════════════════════════════════════
# Approval actions (HR/Admin only)
# ═══════════════════════════════════════════════════════

def _handle_approve(message, employee_id, role, intent_data, history):
    # Approves a pending ticket after RBAC and self-approval checks, records the approval, and notifies employee
    if role not in ADMIN_ROLES:
        return {"text": "Only HR officers, managers, and admins can approve tickets.", "agent": "bot_rbac"}

    tid = intent_data.get("ticket_id", "")
    db, ticket = _resolve_ticket(tid, employee_id, role)

    if not ticket:
        db.close()
        return {"text": "Ticket not found. Please provide the ticket ID (e.g., **approve HRT-20261229-ABC123**).", "agent": "bot"}

    if ticket.employee_id == employee_id:
        db.close()
        return {"text": "You cannot approve your own ticket (AR1 — self-approval blocked).", "agent": "bot_rbac"}

    if ticket.status != "pending":
        db.close()
        return {"text": f"Ticket **{ticket.case_id}** is **{ticket.status}**, not pending. Only pending tickets can be approved.", "agent": "bot"}

    reason = intent_data.get("reason", "Approved via chatbot")
    now = datetime.now(timezone.utc)
    ticket.status = "approved"
    h = list(ticket.history or [])
    h.append({"action": "approved", "by": employee_id, "reason": reason, "at": now.isoformat()})
    ticket.history = h
    db.add(Approval(case_id=ticket.case_id, action="approve", approver=employee_id,
                    approved_at=now, reason=reason,
                    affects_pay=ticket.category in ("salary", "leaving"),
                    affects_employment=ticket.category == "leaving", status="approved"))
    db.commit()
    notify(ticket.case_id, ticket.employee_id, "ticket_approved",
           f"Your ticket {ticket.case_id} has been approved by {employee_id}.")
    db.close()

    return {"text": f"Ticket **{ticket.case_id}** has been **approved**.\nEmployee {ticket.employee_id} has been notified.",
            "ticket_id": ticket.case_id, "agent": "bot_approval"}


def _handle_reject(message, employee_id, role, intent_data, history):
    # Rejects a ticket after RBAC and self-approval checks, closes it, and notifies the employee
    if role not in ADMIN_ROLES:
        return {"text": "Only HR officers, managers, and admins can reject tickets.", "agent": "bot_rbac"}

    tid = intent_data.get("ticket_id", "")
    db, ticket = _resolve_ticket(tid, employee_id, role)

    if not ticket:
        db.close()
        return {"text": "Ticket not found. Please provide the ticket ID.", "agent": "bot"}
    if ticket.employee_id == employee_id:
        db.close()
        return {"text": "You cannot reject your own ticket (AR1).", "agent": "bot_rbac"}
    if ticket.status not in ("pending", "open"):
        db.close()
        return {"text": f"Ticket **{ticket.case_id}** is **{ticket.status}**, cannot reject.", "agent": "bot"}

    reason = intent_data.get("reason", "Rejected via chatbot")
    now = datetime.now(timezone.utc)
    ticket.status = "closed"
    ticket.closed_at = now
    h = list(ticket.history or [])
    h.append({"action": "rejected", "by": employee_id, "reason": reason, "at": now.isoformat()})
    ticket.history = h
    db.add(Approval(case_id=ticket.case_id, action="reject", approver=employee_id,
                    approved_at=now, reason=reason,
                    affects_pay=ticket.category in ("salary", "leaving"),
                    affects_employment=ticket.category == "leaving", status="rejected"))
    db.commit()
    notify(ticket.case_id, ticket.employee_id, "ticket_rejected",
           f"Your ticket {ticket.case_id} has been rejected: {reason}")
    db.close()

    return {"text": f"Ticket **{ticket.case_id}** has been **rejected**.\nEmployee {ticket.employee_id} has been notified.",
            "ticket_id": ticket.case_id, "agent": "bot_approval"}


def _handle_send_back(message, employee_id, role, intent_data, history):
    # Sends a ticket back to the employee for more information, reopening it with status "open"
    if role not in ADMIN_ROLES:
        return {"text": "Only HR officers, managers, and admins can send back tickets.", "agent": "bot_rbac"}

    tid = intent_data.get("ticket_id", "")
    db, ticket = _resolve_ticket(tid, employee_id, role)

    if not ticket:
        db.close()
        return {"text": "Ticket not found. Please provide the ticket ID.", "agent": "bot"}
    if ticket.employee_id == employee_id:
        db.close()
        return {"text": "You cannot send back your own ticket (AR1).", "agent": "bot_rbac"}

    reason = intent_data.get("reason", "Sent back via chatbot — more info needed")
    now = datetime.now(timezone.utc)
    ticket.status = "open"
    h = list(ticket.history or [])
    h.append({"action": "sent_back", "by": employee_id, "reason": reason, "at": now.isoformat()})
    ticket.history = h
    db.add(Approval(case_id=ticket.case_id, action="send_back", approver=employee_id,
                    approved_at=now, reason=reason,
                    affects_pay=False, affects_employment=False, status="pending"))
    db.commit()
    notify(ticket.case_id, ticket.employee_id, "ticket_sent_back",
           f"Your ticket {ticket.case_id} needs more information: {reason}")
    db.close()

    return {"text": f"Ticket **{ticket.case_id}** has been **sent back** to {ticket.employee_id} for more information.",
            "ticket_id": ticket.case_id, "agent": "bot_approval"}


def _handle_challenge(message, employee_id, role, intent_data, history):
    # Lets an employee challenge a closed/approved ticket decision by submitting it for human review
    tid = intent_data.get("ticket_id", "")
    db, ticket = _resolve_ticket(tid, employee_id, role)

    if not ticket:
        db.close()
        return {"text": "Ticket not found. Please provide the ticket ID.", "agent": "bot"}
    if ticket.employee_id != employee_id:
        db.close()
        return {"text": "You can only challenge your own tickets.", "agent": "bot_rbac"}
    if ticket.status not in ("closed", "pending", "approved"):
        db.close()
        return {"text": f"Ticket **{ticket.case_id}** is **{ticket.status}** — only closed or approved tickets can be challenged.", "agent": "bot"}

    reason = intent_data.get("reason", message)
    db.close()

    from src.governance import challenge_outcome
    result = challenge_outcome(ticket.case_id, employee_id, reason)
    if "error" in result:
        return {"text": f"Could not submit challenge: {result['error']}", "agent": "bot"}

    return {
        "text": (f"Your challenge has been submitted (**{result['challenge_id']}**).\n\n"
                 f"A human reviewer (**{result['reviewer']}**) will review your case.\n"
                 f"Ticket **{ticket.case_id}** is now **pending review**."),
        "ticket_id": ticket.case_id, "agent": "bot_challenge",
    }


def _handle_close_ticket(message, employee_id, role, intent_data, history):
    # Closes a ticket (HR/admin only), records the closing timestamp and history entry
    if role not in ADMIN_ROLES:
        return {"text": "Only HR officers and admins can close tickets.", "agent": "bot_rbac"}

    tid = intent_data.get("ticket_id", "")
    db, ticket = _resolve_ticket(tid, employee_id, role)
    if not ticket:
        db.close()
        return {"text": "Ticket not found.", "agent": "bot"}
    if ticket.status == "closed":
        db.close()
        return {"text": f"Ticket **{ticket.case_id}** is already closed.", "agent": "bot"}

    now = datetime.now(timezone.utc)
    ticket.status = "closed"
    ticket.closed_at = now
    h = list(ticket.history or [])
    h.append({"action": "closed", "by": employee_id, "at": now.isoformat()})
    ticket.history = h
    db.commit()
    db.close()
    return {"text": f"Ticket **{ticket.case_id}** has been **closed**.", "ticket_id": ticket.case_id, "agent": "bot_action"}


def _handle_reopen_ticket(message, employee_id, role, intent_data, history):
    # Reopens a closed ticket, allowed for the ticket owner or HR/admin roles
    tid = intent_data.get("ticket_id", "")
    db, ticket = _resolve_ticket(tid, employee_id, role)
    if not ticket:
        db.close()
        return {"text": "Ticket not found.", "agent": "bot"}
    if ticket.employee_id != employee_id and role not in ADMIN_ROLES:
        db.close()
        return {"text": "You can only reopen your own tickets.", "agent": "bot_rbac"}
    if ticket.status != "closed":
        db.close()
        return {"text": f"Ticket **{ticket.case_id}** is **{ticket.status}**, not closed.", "agent": "bot"}

    ticket.status = "open"
    h = list(ticket.history or [])
    h.append({"action": "reopened", "by": employee_id, "at": datetime.now(timezone.utc).isoformat()})
    ticket.history = h
    db.commit()
    db.close()
    return {"text": f"Ticket **{ticket.case_id}** has been **reopened**.", "ticket_id": ticket.case_id, "agent": "bot_action"}


def _handle_escalate_ticket(message, employee_id, role, intent_data, history):
    # Bumps a ticket's priority to urgent (or high if already urgent)
    tid = intent_data.get("ticket_id", "")
    db, ticket = _resolve_ticket(tid, employee_id, role)
    if not ticket:
        db.close()
        return {"text": "Ticket not found.", "agent": "bot"}

    old_pri = ticket.priority
    ticket.priority = "urgent" if old_pri != "urgent" else "high"
    h = list(ticket.history or [])
    h.append({"action": "escalated", "to": ticket.priority, "by": employee_id, "at": datetime.now(timezone.utc).isoformat()})
    ticket.history = h
    db.commit()
    db.close()
    return {"text": f"Ticket **{ticket.case_id}** escalated from **{old_pri}** to **{ticket.priority}**.",
            "ticket_id": ticket.case_id, "agent": "bot_action"}


def _handle_reassign(message, employee_id, role, intent_data, history):
    # Reassigns a ticket's owner to another employee (HR/admin only)
    if role not in ADMIN_ROLES:
        return {"text": "Only HR officers and admins can reassign tickets.", "agent": "bot_rbac"}

    tid = intent_data.get("ticket_id", "")
    assign_to = intent_data.get("assign_to", "")

    if not assign_to:
        match = re.search(r"(?:to|assign)\s+([A-Z0-9]+)", message, re.IGNORECASE)
        assign_to = match.group(1) if match else ""

    if not assign_to:
        return {"text": "Who should I assign this to? Say **reassign HRT-... to E003**.", "agent": "bot"}

    db, ticket = _resolve_ticket(tid, employee_id, role)
    if not ticket:
        db.close()
        return {"text": "Ticket not found.", "agent": "bot"}

    emp = db.query(Employee).filter(Employee.id == assign_to).first()
    if not emp:
        db.close()
        return {"text": f"Employee **{assign_to}** not found.", "agent": "bot"}

    ticket.owner = assign_to
    h = list(ticket.history or [])
    h.append({"action": "reassigned", "to": assign_to, "by": employee_id, "at": datetime.now(timezone.utc).isoformat()})
    ticket.history = h
    db.commit()
    db.close()
    return {"text": f"Ticket **{ticket.case_id}** reassigned to **{emp.name}** ({assign_to}).",
            "ticket_id": ticket.case_id, "agent": "bot_action"}


def _handle_agent_activity(message, employee_id, role, intent_data, history):
    # Displays the full audit log of agent actions for a specific ticket
    tid = intent_data.get("ticket_id", "")
    db, ticket = _resolve_ticket(tid, employee_id, role)
    if not ticket:
        db.close()
        return {"text": "Ticket not found. Give me a ticket ID to see agent activity.", "agent": "bot"}

    if ticket.employee_id != employee_id and role not in ADMIN_ROLES:
        db.close()
        return {"text": "You can only view agent activity for your own tickets.", "agent": "bot_rbac"}

    logs = db.query(AuditLog).filter(AuditLog.case_id == ticket.case_id).order_by(AuditLog.timestamp).all()
    db.close()

    if not logs:
        return {"text": f"No agent activity recorded for **{ticket.case_id}**.", "agent": "bot_agents"}

    lines = [f"**Agent activity for {ticket.case_id}:**\n"]
    for l in logs[:15]:
        actor = l.actor or "system"
        lines.append(f"- **{actor}** → {l.action} ({l.step}) at {str(l.timestamp)[:19]}")

    return {"text": "\n".join(lines), "ticket_id": ticket.case_id, "agent": "bot_agents"}


# ═══════════════════════════════════════════════════════
# Existing handlers (kept as-is)
# ═══════════════════════════════════════════════════════

def _handle_policy_question(message, employee_id, role, intent_data, history):
    # Searches HR policies by keyword relevance, then uses Gemini LLM to synthesize a cited answer
    db = SessionLocal()
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    country = emp.country if emp else "all"
    query = intent_data.get("query", message)
    keywords = set(query.lower().split()) - {"i", "a", "the", "is", "my", "can", "how", "what", "do", "about", "policy"}
    policies = db.query(Policy).filter(Policy.country.in_([country, "all"])).all()
    matched = []
    for p in policies:
        searchable = (p.title + " " + p.body).lower()
        score = sum(1 for kw in keywords if kw in searchable)
        if score > 0:
            matched.append((score, p))
    matched.sort(key=lambda x: x[0], reverse=True)
    db.close()

    if not matched:
        return {"text": "I couldn't find a matching policy. Want me to create a ticket for HR?",
                "actions": ["create ticket"], "agent": "bot_policy"}

    top = matched[:3]
    ctx = "\n\n".join(f"Policy: {p.title} (v{p.version})\n{p.body}" for _, p in top)
    llm = call_gemini(
        f"Employee question: {message}\nCountry: {country}\n\nPolicies:\n{ctx}\n\nAnswer using only these policies.",
        model_tier="flash", system_instruction=RESPONSE_SYSTEM,
        case_id="BOT", run_id="bot-policy", agent_name="bot_policy", max_output_tokens=300,
    )
    if llm["text"] and not llm["error"]:
        cites = ", ".join(f"{p.title} (v{p.version})" for _, p in top)
        return {"text": f"{llm['text']}\n\n*Sources: {cites}*", "policies_cited": len(top),
                "tokens": llm.get("total_tokens", 0), "agent": "bot_policy"}
    p = top[0][1]
    return {"text": f"Based on **{p.title}** (v{p.version}):\n\n{p.body[:300]}...",
            "agent": "bot_policy"}


def _handle_leave_balance(message, employee_id, role, intent_data, history):
    # Retrieves and displays the employee's annual and sick leave balance from the database
    db = SessionLocal()
    balances = db.query(LeaveBalance).filter(LeaveBalance.employee_id == employee_id).all()
    db.close()
    if not balances:
        return {"text": "No leave balance records found. Contact HR for help.", "agent": "bot_leave"}
    lines = ["**Your leave balance:**\n"]
    for b in balances:
        lines.append(f"- **{b.leave_type.title()}:** {b.balance} days remaining (used {b.used} of {b.entitlement}, {b.year})")
    lines.append("\nSay **request leave** to raise a leave ticket.")
    return {"text": "\n".join(lines), "agent": "bot_leave", "actions": ["request leave", "leave policy"]}


def _handle_payroll_info(message, employee_id, role, intent_data, history):
    # Retrieves and displays the employee's own salary, currency, and payment date
    db = SessionLocal()
    record = db.query(PayrollRecord).filter(PayrollRecord.employee_id == employee_id).first()
    db.close()
    if not record:
        return {"text": "No payroll records found. Contact payroll for help.", "agent": "bot_payroll"}
    return {
        "text": (f"**Your payroll info:**\n\n"
                 f"- **Salary:** {record.salary} {record.currency}\n"
                 f"- **Payment date:** {record.payment_date}\n\n"
                 f"For salary changes, say **request salary review**."),
        "agent": "bot_payroll",
    }


def _handle_escalate(message, employee_id, role, intent_data, history):
    # Creates a high-priority ticket and escalates directly to a human HR team member
    case_id = f"HRT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    db = SessionLocal()
    ticket = Ticket(
        case_id=case_id, employee_id=employee_id,
        category="workplace_concern", priority="high", channel="chat",
        subject="Employee requested human assistance", description=message,
        status="pending", multi_area=False,
        history=[{"action": "escalated_to_human", "channel": "chat_bot", "at": datetime.now(timezone.utc).isoformat()}],
    )
    db.add(ticket)
    db.commit()
    db.close()
    notify(case_id, employee_id, "escalated_to_human", f"Request forwarded to HR. Ticket: {case_id}")

    return {
        "text": (f"I've created ticket **{case_id}** and escalated to our HR team.\n"
                 f"Someone will reach out to you personally.\n\n**Status:** Pending — awaiting human review"),
        "ticket_id": case_id, "status": "pending", "agent": "bot_escalation",
    }


def _handle_general(message, employee_id, role, intent_data, history):
    # Handles unclassified questions by sending them to Gemini LLM for a general HR response
    llm = call_gemini(
        f"Employee {employee_id} (role: {role}) asks: {message}",
        model_tier="flash", system_instruction=RESPONSE_SYSTEM,
        case_id="BOT", run_id="bot-general", agent_name="bot_general", max_output_tokens=250,
    )
    if llm["text"] and not llm["error"]:
        return {"text": llm["text"], "tokens": llm.get("total_tokens", 0), "agent": "bot_general"}
    return {
        "text": "I'd be happy to help! Try:\n- **Show my tickets**\n- **Check leave balance**\n- **What's the leave policy?**\n- **Talk to HR**",
        "actions": ["show my tickets", "check leave balance", "leave policy", "talk to HR"],
        "agent": "bot_general",
    }


# ═══════════════════════════════════════════════════════
# Handler registry
# ═══════════════════════════════════════════════════════

INTENT_HANDLERS = {
    "greeting": _handle_greeting,
    "create_ticket": _handle_create_ticket,
    "check_status": _handle_check_status,
    "list_tickets": _handle_list_tickets,
    "approve_ticket": _handle_approve,
    "reject_ticket": _handle_reject,
    "send_back_ticket": _handle_send_back,
    "challenge_ticket": _handle_challenge,
    "close_ticket": _handle_close_ticket,
    "reopen_ticket": _handle_reopen_ticket,
    "escalate_ticket": _handle_escalate_ticket,
    "reassign_ticket": _handle_reassign,
    "agent_activity": _handle_agent_activity,
    "policy_question": _handle_policy_question,
    "leave_balance": _handle_leave_balance,
    "payroll_info": _handle_payroll_info,
    "escalate_human": _handle_escalate,
    "general_question": _handle_general,
}


def _log(employee_id, step, action, details):
    # Writes a chatbot audit log entry to the database for observability and traceability
    try:
        db = SessionLocal()
        db.add(AuditLog(
            case_id="BOT", run_id=f"bot-{employee_id}",
            step=step, actor="chat_bot", action=action,
            details=details[:500], timestamp=datetime.now(timezone.utc),
        ))
        db.commit()
        db.close()
    except Exception:
        pass
