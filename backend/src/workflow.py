"""
HireDesk LangGraph Workflow — 9-agent pipeline with SQLite persistence.

Flow: intake → triage → info → route → [subagents] → validate → synthesize → approve → close
Uses Gemini (Flash/Pro) for agent intelligence with rule-based fallbacks.
"""
from typing import Dict, Any, Optional, List
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

try:
    from langgraph.checkpoint.sqlite import SqliteSaver
    _USE_SQLITE = True
except ImportError:
    _USE_SQLITE = False
from pydantic import BaseModel, Field
from datetime import datetime, timezone, timedelta
import uuid
import json

from src.database import SessionLocal, AuditLog
from src.DatabaseModels import Ticket, Employee
from src.llm import call_gemini
from src.hooks import pre_tool_check, post_tool_check
from src.operations import (
    sanitize_input, mask_pii, detect_duplicate, notify,
    check_idempotency, mark_completed,
    scratchpad_write,
)
from src.governance import check_token_budget, check_and_alert
from src.cache import cache_get, cache_set
from src.sla import set_due_date, check_forbidden_content


# ===== Workflow State =====

class TicketState(BaseModel):
    case_id: str = Field(default="", description="HRT-YYYYMMDD-XXXXXX")
    run_id: str = Field(default="", description="Unique run ID")
    employee_id: str = Field(default="", description="Employee ID")
    category: str = Field(default="", description="Ticket category")
    priority: str = Field(default="medium")
    channel: str = Field(default="web")
    subject: str = Field(default="")
    description: str = Field(default="")
    multi_area: bool = Field(default=False)
    status: str = Field(default="open")
    current_step: str = Field(default="intake")
    step_number: int = Field(default=0)
    needed_agents: List[str] = Field(default_factory=list)
    agent_results: Dict[str, Any] = Field(default_factory=dict)
    validation_result: str = Field(default="")
    needs_human_approval: bool = Field(default=False)
    needs_hr_review: bool = Field(default=False)
    approval_reason: str = Field(default="")
    approver_id: str = Field(default="")
    approver_role: str = Field(default="")
    approver_name: str = Field(default="")
    backup_approver_id: str = Field(default="")
    final_response: str = Field(default="")
    error: Optional[str] = Field(default=None)
    history: List[Dict[str, Any]] = Field(default_factory=list)
    total_tokens: int = Field(default=0)
    total_cost: float = Field(default=0.0)
    caller_role: str = Field(default="employee")


def _log(db, case_id, run_id, step, actor, action, details=None):
    # Writes an audit log entry for a workflow step to the database
    db.add(AuditLog(case_id=case_id, run_id=run_id, step=step,
                    actor=actor, action=action, details=details))
    db.commit()


# ===== Node: Intake =====

def intake_node(state: TicketState) -> Dict[str, Any]:
    # Loads the ticket from DB, sanitizes input, checks for duplicates, and sets the SLA due date
    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.case_id == state.case_id).first()
    if not ticket:
        db.close()
        return {"error": f"Ticket {state.case_id} not found", "status": "failed"}

    # SP1: sanitize untrusted input
    subj_check = sanitize_input(ticket.subject or "", "subject")
    desc_check = sanitize_input(ticket.description or "", "description")
    if subj_check["injection_detected"] or desc_check["injection_detected"]:
        _log(db, state.case_id, state.run_id, "intake", "system", "injection_detected",
             f"subject={subj_check['injection_detected']} desc={desc_check['injection_detected']}")

    # AR4: duplicate detection
    dup = detect_duplicate(ticket.employee_id, ticket.subject or "", ticket.description or "")
    if dup:
        _log(db, state.case_id, state.run_id, "intake", "system", "duplicate_detected",
             f"duplicate_of={dup['duplicate_of']} match={dup['match']}")

    data = {
        "employee_id": ticket.employee_id,
        "category": ticket.category,
        "priority": ticket.priority,
        "channel": ticket.channel,
        "subject": ticket.subject,
        "description": ticket.description or "",
        "multi_area": bool(ticket.multi_area),
    }
    # TM7: set SLA due date based on priority
    set_due_date(state.case_id, data["priority"])

    _log(db, state.case_id, state.run_id, "intake", "system", "case_loaded",
         mask_pii(f"employee={data['employee_id']} category={data['category']}"))
    db.close()

    return {
        **data,
        "current_step": "triage",
        "step_number": state.step_number + 1,
        "history": state.history + [{"step": "intake", "action": "loaded", "at": datetime.now(timezone.utc).isoformat()}],
    }


# ===== Node: Triage (Agent 3) =====

def triage_node(state: TicketState) -> Dict[str, Any]:
    # Runs the Triage Agent to classify category, priority, and multi-area using Gemini LLM
    from src.agents.ticket_triage import TicketTriage
    db = SessionLocal()
    result = TicketTriage().run(state.case_id, state.run_id, db)
    db.close()

    triage = result.get("result", {})
    return {
        "category": triage.get("category", state.category),
        "priority": triage.get("priority", state.priority),
        "multi_area": triage.get("multi_area", state.multi_area),
        "agent_results": {**state.agent_results, "triage": result},
        "current_step": "employee_info",
        "step_number": state.step_number + 1,
        "history": state.history + [{"step": "triage", "action": "classified", "at": datetime.now(timezone.utc).isoformat()}],
    }


# ===== Node: Employee Info (Agent 5) =====

def employee_info_node(state: TicketState) -> Dict[str, Any]:
    # Runs the Employee Info Agent to verify employee record completeness
    from src.agents import employee_info
    db = SessionLocal()
    result = employee_info.run(state.case_id, state.run_id, db)
    db.close()

    return {
        "agent_results": {**state.agent_results, "employee_info": result},
        "current_step": "route",
        "step_number": state.step_number + 1,
        "history": state.history + [{"step": "employee_info", "action": "checked", "at": datetime.now(timezone.utc).isoformat()}],
    }


# ===== Node: Route (Agent 1 — Ticket Orchestrator) =====

def route_node(state: TicketState) -> Dict[str, Any]:
    # Runs the Orchestrator Agent to decide which subagents are needed and who should approve
    from src.agents.ticket_orchestrator import TicketOrchestrator
    db = SessionLocal()
    result = TicketOrchestrator().run(state.case_id, state.run_id, db)
    db.close()

    res = result.get("result", {})
    needed = res.get("agents_needed", res.get("needed_agents", []))
    return {
        "needed_agents": needed,
        "approver_id": res.get("approver_id", ""),
        "approver_role": res.get("approver_role", ""),
        "approver_name": res.get("approver_name", ""),
        "backup_approver_id": res.get("backup_approver_id", ""),
        "agent_results": {**state.agent_results, "orchestrator": result},
        "current_step": "execute_subagents",
        "step_number": state.step_number + 1,
        "history": state.history + [{"step": "route", "action": "routed", "agents": needed,
                                      "approver": res.get("approver_id", ""),
                                      "at": datetime.now(timezone.utc).isoformat()}],
    }


# ===== Node: Execute Subagents =====

def execute_subagents_node(state: TicketState) -> Dict[str, Any]:
    # Dispatches each needed subagent with pre/post tool hooks, collects results and approval flags
    import importlib
    agent_map = {
        "policy_knowledge": ("src.agents.policy_knowledge", "PolicyKnowledge"),
        "hr_resolution": ("src.agents.hr_resolution", None),
        "payroll_support": ("src.agents.payroll_support", None),
        "project_management": ("src.agents.project_management", None),
    }

    results = dict(state.agent_results)
    needs_approval = False
    needs_review = False
    approval_reason = ""

    caller_role = state.caller_role or "employee"
    caller_emp = state.employee_id

    for agent_name in state.needed_agents:
        if agent_name not in agent_map:
            continue

        # ── PreToolUse hook (CS13) ──
        pre = pre_tool_check(
            tool_name=agent_name,
            case_id=state.case_id,
            run_id=state.run_id,
            caller_employee_id=caller_emp,
            caller_role=caller_role,
            target_employee_id=caller_emp,
            category=state.category,
            priority=state.priority,
        )
        if not pre["allowed"]:
            results[agent_name] = {
                "agent": agent_name, "case_id": state.case_id,
                "status": "blocked", "result": {}, "error": pre["reason"],
            }
            continue

        module_path, class_name = agent_map[agent_name]
        mod = importlib.import_module(module_path)

        db = SessionLocal()
        if class_name:
            result = getattr(mod, class_name)().run(state.case_id, state.run_id, db)
        else:
            result = mod.run(state.case_id, state.run_id, db)
        db.close()

        # ── PostToolUse hook (CS14) ──
        post = post_tool_check(
            tool_name=agent_name,
            case_id=state.case_id,
            run_id=state.run_id,
            caller_employee_id=caller_emp,
            result=result,
        )
        result = post["result"]

        results[agent_name] = result

        # CS3: write agent summary to scratchpad
        agent_summary = str(result.get("result", {}))[:300]
        scratchpad_write(state.case_id, agent_name, f"{agent_name}_result", agent_summary)

        if result.get("status") == "needs_approval":
            needs_approval = True
            approval_reason = result.get("result", {}).get("reason", "Approval required")
        elif result.get("status") == "needs_review":
            needs_review = True

    return {
        "agent_results": results,
        "needs_human_approval": needs_approval,
        "needs_hr_review": needs_review,
        "approval_reason": approval_reason,
        "current_step": "validate",
        "step_number": state.step_number + 1,
        "history": state.history + [{"step": "execute_subagents", "action": "executed",
                                      "agents": state.needed_agents, "at": datetime.now(timezone.utc).isoformat()}],
    }


# ===== Node: Quality Validation (Agent 8) =====

def validate_node(state: TicketState) -> Dict[str, Any]:
    # Runs the Quality Validation Agent to check all subagent outputs for completeness and policy compliance
    from src.agents import quality_validation
    db = SessionLocal()
    result = quality_validation.run(
        state.case_id, state.run_id, db,
        agent_results=list(state.agent_results.values())
    )
    db.close()

    validation = result.get("result", {}).get("validation", "valid")
    return {
        "validation_result": validation,
        "agent_results": {**state.agent_results, "quality_validation": result},
        "current_step": "synthesize",
        "step_number": state.step_number + 1,
        "history": state.history + [{"step": "validate", "action": validation, "at": datetime.now(timezone.utc).isoformat()}],
    }


# ===== Node: Synthesize =====

AGENT_DISPLAY_NAMES = {
    "triage": "Ticket Triage Agent",
    "orchestrator": "Ticket Orchestrator",
    "employee_info": "Employee Info Agent",
    "policy_knowledge": "Policy Knowledge Agent",
    "hr_resolution": "HR Resolution Agent",
    "payroll_support": "Payroll Support Agent",
    "quality_validation": "Quality Validation Agent",
    "project_management": "Project Management Agent",
    "analytics": "Analytics Agent",
}

SYNTHESIZE_SYSTEM = """You are the final response writer for HireDesk HR system.
Write a clear, professional response directly addressing the employee.
Rules:
- Start by answering the employee's question or acknowledging their request
- Describe what was done in natural language (e.g. "We verified your identity",
  "We checked company policy", "Your leave balance was reviewed") — do NOT
  mention internal agent names, system components, or technical workflow steps
- Include the relevant findings and policy details the employee needs
- If approval is needed, clearly explain what happens next and who will act
- Never promise pay changes, promotions, or employment decisions
- Keep the response under 200 words
- Be warm, professional, and direct — write as if speaking to the employee"""


def _get_agent_list(all_agents_used):
    """Return a comma-separated list of agent display names for audit logging."""
    return ", ".join(AGENT_DISPLAY_NAMES.get(a, a) for a in all_agents_used)


def synthesize_node(state: TicketState) -> Dict[str, Any]:
    # Combines all agent results into a final employee-facing response using Gemini LLM or rule-based fallback
    agent_sections = []
    all_agents_used = list(state.agent_results.keys())

    for name, result in state.agent_results.items():
        display = AGENT_DISPLAY_NAMES.get(name, name)
        r = result.get("result", {})
        status = result.get("status", "unknown")

        if isinstance(r, dict):
            response = r.get("response", r.get("answer", r.get("summary", r.get("resolution", ""))))
            summary = response or str(r)[:200]
        else:
            summary = str(r)[:200]

        agent_sections.append(f"**{display}** (status: {status}): {summary}")

    agent_context = "\n\n".join(agent_sections) if agent_sections else "No agent results available."

    agent_list = _get_agent_list(all_agents_used)

    import hashlib as _hl
    _ctx_hash = _hl.sha256(agent_context.encode()).hexdigest()[:16]
    cache_key_parts = (state.category, state.subject or "",
                       str(state.needs_human_approval), _ctx_hash)
    cached = cache_get("synthesize", *cache_key_parts,
                       case_id=state.case_id, run_id=state.run_id)

    if cached:
        final = cached["text"]
        method = "cache_hit"
        tokens = 0
        cost = 0.0
    else:
        prompt = (
            f"Employee ticket: {state.subject}\n"
            f"Category: {state.category} | Priority: {state.priority}\n"
            f"Description: {state.description or 'N/A'}\n"
            f"Needs approval: {state.needs_human_approval}\n\n"
            f"Agent findings:\n{agent_context}\n\n"
            f"Write a friendly response to the employee summarizing the findings. "
            f"Do NOT mention agent names — describe what was found, not who found it."
        )

        llm_result = call_gemini(
            prompt,
            model_tier="pro",
            system_instruction=SYNTHESIZE_SYSTEM,
            case_id=state.case_id,
            run_id=state.run_id,
            agent_name="synthesize",
            max_output_tokens=512,
        )

        if llm_result["text"] and not llm_result["error"]:
            final = llm_result["text"]
            method = "gemini-3.5-flash-lite"
            tokens = llm_result["total_tokens"]
            cost = llm_result["cost_estimate"]
            cache_set("synthesize", {"text": final}, *cache_key_parts,
                      case_id=state.case_id, run_id=state.run_id)
        else:
            lines = []
            for name, result in state.agent_results.items():
                if name in ("triage", "employee_info", "orchestrator", "quality_validation"):
                    continue
                r = result.get("result", {})
                if isinstance(r, dict):
                    response = r.get("response", r.get("answer", r.get("summary", "")))
                    if response:
                        lines.append(response)
                else:
                    text_r = str(r)[:150]
                    if text_r:
                        lines.append(text_r)
            if not lines:
                lines.append("Your request has been received and is being processed by our HR team.")
            final = "\n\n".join(lines)
            method = "rule-based-fallback"
            tokens = 0
            cost = 0.0

    # IT1: check for forbidden promises in the response
    violations = check_forbidden_content(final)
    if violations:
        final = "Your request has been received and is being reviewed by our HR team. You will be notified of the outcome."

    db = SessionLocal()
    _log(db, state.case_id, state.run_id, "synthesize", "system", "synthesized",
         f"method={method} tokens={tokens} agents={agent_list} forbidden_violations={len(violations)}")
    db.close()

    return {
        "final_response": final,
        "current_step": "approve" if state.needs_human_approval else "close",
        "needs_hr_review": state.needs_hr_review,
        "step_number": state.step_number + 1,
        "total_tokens": state.total_tokens + tokens,
        "total_cost": state.total_cost + cost,
        "history": state.history + [{"step": "synthesize", "action": "combined",
                                      "method": method, "agents": all_agents_used,
                                      "at": datetime.now(timezone.utc).isoformat()}],
    }


# ===== Node: Approve =====

def approve_node(state: TicketState) -> Dict[str, Any]:
    # Sets ticket status to pending, assigns the approver, and notifies them for human review
    db = SessionLocal()
    _log(db, state.case_id, state.run_id, "approve", "system", "approval_required",
         f"approver={state.approver_id} ({state.approver_role}); reason={state.approval_reason}")

    ticket = db.query(Ticket).filter(Ticket.case_id == state.case_id).first()
    if ticket:
        ticket.status = "pending"
        if state.approver_id:
            ticket.owner = state.approver_id
        history = list(ticket.history or [])
        history.append({"action": "approval_required", "reason": state.approval_reason,
                        "assigned_to": state.approver_id, "approver_role": state.approver_role,
                        "at": datetime.now(timezone.utc).isoformat()})
        ticket.history = history
        db.commit()

    # Notify the assigned approver
    if state.approver_id:
        notify(state.case_id, state.approver_id, "approval_assigned",
               f"Ticket {state.case_id} needs your approval ({state.category}, {state.priority}). "
               f"Raised by employee {state.employee_id}.")

    db.close()

    return {
        "status": "pending",
        "current_step": "close",
        "step_number": state.step_number + 1,
        "history": state.history + [{"step": "approve", "action": "pending_human",
                                      "approver": state.approver_id,
                                      "reason": state.approval_reason, "at": datetime.now(timezone.utc).isoformat()}],
    }


# ===== Node: Close =====

AUTOCLOSE_CATEGORIES = {"policy", "policy_question"}


def close_node(state: TicketState) -> Dict[str, Any]:
    # Determines final ticket status (closed/open/pending), saves response, and sends notifications
    if state.needs_human_approval:
        final_status = "pending"
    elif state.needs_hr_review or state.category not in AUTOCLOSE_CATEGORIES:
        final_status = "open"
    else:
        final_status = "closed"

    db = SessionLocal()

    ticket = db.query(Ticket).filter(Ticket.case_id == state.case_id).first()
    if ticket:
        ticket.status = final_status
        if state.final_response:
            ticket.response = state.final_response
        if final_status == "closed":
            ticket.closed_at = datetime.now(timezone.utc)
        history = list(ticket.history or [])
        history.append({"action": f"workflow_{final_status}", "at": datetime.now(timezone.utc).isoformat(),
                        "agents_used": list(state.agent_results.keys()),
                        "validation": state.validation_result})
        ticket.history = history
        db.commit()

    _log(db, state.case_id, state.run_id, "close", "system", f"case_{final_status}",
         json.dumps({"agents": list(state.agent_results.keys()), "validation": state.validation_result}))

    if ticket:
        if final_status == "closed":
            notify(state.case_id, state.employee_id, "ticket_closed",
                   f"Your ticket {state.case_id} has been resolved.")
        elif final_status == "pending":
            reviewer = state.approver_name or state.approver_role or "HR"
            notify(state.case_id, state.employee_id, "approval_pending",
                   f"Your ticket {state.case_id} requires approval and has been assigned to {reviewer} for review.")
        elif final_status == "open":
            notify(state.case_id, state.employee_id, "ticket_open",
                   f"Your ticket {state.case_id} has been processed and is awaiting review.")

    db.close()

    return {
        "status": final_status,
        "current_step": "done",
        "step_number": state.step_number + 1,
        "history": state.history + [{"step": "close", "action": final_status, "at": datetime.now(timezone.utc).isoformat()}],
    }


# ===== Conditional Routing =====

def should_approve(state: TicketState) -> str:
    # Conditional edge: routes to approve node if human approval is needed, otherwise to close
    if state.needs_human_approval:
        return "approve"
    return "close"


# ===== Build Graph =====

workflow = StateGraph(TicketState)

workflow.add_node("intake", intake_node)
workflow.add_node("triage", triage_node)
workflow.add_node("employee_info", employee_info_node)
workflow.add_node("route", route_node)
workflow.add_node("execute_subagents", execute_subagents_node)
workflow.add_node("validate", validate_node)
workflow.add_node("synthesize", synthesize_node)
workflow.add_node("approve", approve_node)
workflow.add_node("close", close_node)

workflow.add_edge(START, "intake")
workflow.add_edge("intake", "triage")
workflow.add_edge("triage", "employee_info")
workflow.add_edge("employee_info", "route")
workflow.add_edge("route", "execute_subagents")
workflow.add_edge("execute_subagents", "validate")
workflow.add_edge("validate", "synthesize")
workflow.add_conditional_edges("synthesize", should_approve, {"approve": "approve", "close": "close"})
workflow.add_edge("approve", "close")
workflow.add_edge("close", END)

import os
_db_path = os.path.join(os.path.dirname(__file__), "..", "data", "checkpoints.sqlite")
if _USE_SQLITE:
    import sqlite3
    _conn = sqlite3.connect(_db_path, check_same_thread=False)
    checkpointer = SqliteSaver(_conn)
else:
    checkpointer = MemorySaver()

compiled_workflow = workflow.compile(checkpointer=checkpointer)


# ===== Public API =====

def run_ticket_workflow(case_id: str, caller_role: str = "employee") -> Dict[str, Any]:
    """Run the full agent pipeline for a ticket. Returns final state."""
    run_id = str(uuid.uuid4())

    # RO2: idempotency — return cached result if same case already processed this session
    cached = check_idempotency(case_id, run_id="any")
    if cached:
        return cached["result"]

    initial = TicketState(case_id=case_id, run_id=run_id, caller_role=caller_role)
    config = {"configurable": {"thread_id": f"{case_id}-{run_id}", "checkpoint_ns": "default"}}

    try:
        result = compiled_workflow.invoke(initial.model_dump(), config=config)
        output = {
            "case_id": case_id,
            "run_id": run_id,
            "status": result.get("status", "unknown"),
            "agents_used": list(result.get("agent_results", {}).keys()),
            "validation": result.get("validation_result", ""),
            "final_response": result.get("final_response", ""),
            "needs_approval": result.get("needs_human_approval", False),
            "steps": result.get("step_number", 0),
            "total_tokens": result.get("total_tokens", 0),
            "total_cost": result.get("total_cost", 0.0),
            "history": result.get("history", []),
        }
        budget = check_token_budget(case_id, output.get("total_tokens", 0))
        output["budget"] = budget

        alert = check_and_alert(case_id, output)
        if alert:
            output["alert"] = alert

        mark_completed(case_id, run_id, output)
        return output
    except Exception as e:
        error_output = {"case_id": case_id, "run_id": run_id, "status": "failed", "error": str(e)}
        check_and_alert(case_id, error_output)
        return error_output
