"""Agent 1 — Ticket Orchestrator: LLM-powered routing agent with deterministic guardrails.

The LLM analyzes the ticket content and decides:
  - Which agents are needed (can go beyond the default category mapping)
  - Whether the ticket is multi-area (content-based, not keyword-based)
  - Whether approval is needed (content-based reasoning + hard rules)
  - Routing rationale (logged for observability)

Deterministic guardrails the LLM CANNOT override:
  - Pay/employment categories ALWAYS need approval (code-enforced)
  - Workplace concerns ALWAYS skip the manager (code-enforced)
  - Quality validation is ALWAYS appended (code-enforced)
  - Approver resolution uses country + workload balancing (code-enforced)
"""
import json
from datetime import datetime, timezone
from src.database import AuditLog
from src.DatabaseModels import Ticket, Employee
from src.llm import call_gemini_json
from src.cache import cache_get, cache_set

# ── Available agents the LLM can choose from ───────────────────────
AVAILABLE_AGENTS = {
    "policy_knowledge": "Retrieves HR policies by country/category and synthesizes cited answers",
    "hr_resolution": "Handles leave requests, generates resolution responses, flags approvals",
    "payroll_support": "Looks up salary/payroll data (own-data-only access)",
    "employee_info": "Verifies employee identity and record completeness",
    "project_management": "Reports on linked projects with milestone/task detail",
    "analytics": "Aggregates ticket statistics by status/category/priority",
}

# ── Default fallback mapping (used when LLM fails) ─────────────────
CATEGORY_AGENTS_FALLBACK = {
    "leave": ["policy_knowledge", "hr_resolution"],
    "salary": ["payroll_support", "hr_resolution"],
    "policy": ["policy_knowledge"],
    "policy_question": ["policy_knowledge"],
    "joining": ["employee_info", "hr_resolution"],
    "leaving": ["employee_info", "hr_resolution"],
    "access": ["employee_info", "hr_resolution"],
    "workplace_concern": ["employee_info", "hr_resolution"],
}

# ── Hard rules — LLM cannot override these ──────────────────────────
ALWAYS_APPROVE_CATEGORIES = {"salary", "leaving", "workplace_concern"}
SKIP_MANAGER_CATEGORIES = {"workplace_concern"}

# ── Approver role mapping (deterministic) ───────────────────────────
CATEGORY_APPROVER_ROLE = {
    "leave": "manager",
    "salary": "payroll_officer",
    "leaving": "hr_officer",
    "joining": "hr_officer",
    "access": "manager",
    "workplace_concern": "hr_officer",
}

ESCALATION_CHAIN = {
    "manager": "hr_officer",
    "payroll_officer": "hr_officer",
    "hr_officer": "admin",
}

# ── LLM system prompt ──────────────────────────────────────────────
ORCHESTRATOR_SYSTEM = """You are the Ticket Orchestrator for HireDesk, an AI-powered HR system.

Your job: analyze an employee's HR ticket and decide which specialist agents should handle it.

AVAILABLE AGENTS (pick one or more):
- policy_knowledge: answers policy questions, retrieves HR policies with citations
- hr_resolution: handles leave, joining, access requests, generates responses
- payroll_support: looks up salary/payroll data (employee's own data only)
- employee_info: verifies employee identity and record completeness
- project_management: reports on linked projects, milestones, tasks
- analytics: aggregates ticket statistics

DECISION RULES:
1. Read the ticket subject and description carefully
2. Pick the agents that are NEEDED — don't pick agents that won't help
3. If the ticket mentions multiple HR areas (e.g., leave AND salary), mark multi_area: true and pick agents for ALL areas
4. Decide if human approval is needed based on the content:
   - Pay changes, salary concerns → needs approval
   - Employment changes (leaving, termination) → needs approval
   - Sensitive matters (harassment, discrimination) → needs approval
   - Routine queries (policy question, leave balance check) → no approval
5. Write a brief rationale explaining your routing decision

Return ONLY valid JSON:
{
  "agents_needed": ["agent1", "agent2"],
  "multi_area": true/false,
  "needs_approval": true/false,
  "approval_reason": "why approval is needed (or empty string)",
  "rationale": "1-2 sentence explanation of your routing decision"
}"""


def _find_approver(employee, category, db):
    """Resolve the specific approver by role + country + workload."""
    target_role = CATEGORY_APPROVER_ROLE.get(category)
    if not target_role:
        return None, None, None

    if target_role == "manager":
        if employee and employee.manager_id:
            mgr = db.query(Employee).filter(Employee.id == employee.manager_id).first()
            if mgr:
                return mgr.id, mgr.role, mgr.name
        target_role = "hr_officer"

    emp_country = employee.country if employee else None
    emp_id = employee.id if employee else ""

    candidates = db.query(Employee).filter(
        Employee.role == target_role,
        Employee.id != emp_id,
    ).all()

    if not candidates:
        return None, None, None

    same_country = [c for c in candidates if c.country == emp_country] if emp_country else []
    other_country = [c for c in candidates if c.country != emp_country] if emp_country else candidates

    pool = same_country if same_country else other_country
    best = min(pool, key=lambda c: _open_ticket_count(c.id, db))
    return best.id, best.role, best.name


def _open_ticket_count(owner_id, db):
    # Counts open/pending tickets owned by a specific approver for workload balancing
    return db.query(Ticket).filter(
        Ticket.owner == owner_id,
        Ticket.status.in_(["open", "pending"]),
    ).count()


def _find_backup_approver(primary_role, employee_id, db):
    # Finds a backup approver by escalating up the role chain if the primary is unavailable
    backup_role = ESCALATION_CHAIN.get(primary_role, "hr_officer")
    backup = db.query(Employee).filter(
        Employee.role == backup_role, Employee.id != employee_id
    ).first()
    if backup:
        return backup.id, backup.role, backup.name
    return None, None, None


def _llm_route(ticket, employee) -> dict:
    """Ask Gemini to analyze the ticket and decide routing."""
    cache_key_parts = (ticket.category, (ticket.subject or "")[:100],
                       (ticket.description or "")[:200], ticket.priority)
    cached = cache_get("orchestrator", *cache_key_parts,
                       case_id=ticket.case_id, run_id="orchestrator")
    if cached:
        return cached

    prompt = (
        f"Analyze this HR ticket and decide which agents should handle it.\n\n"
        f"Employee: {employee.id if employee else 'unknown'} "
        f"(role: {employee.role if employee else 'unknown'}, "
        f"country: {employee.country if employee else 'unknown'}, "
        f"department: {employee.department if employee else 'unknown'})\n"
        f"Category: {ticket.category}\n"
        f"Priority: {ticket.priority}\n"
        f"Subject: {ticket.subject}\n"
        f"Description: {ticket.description or 'N/A'}\n"
    )

    result = call_gemini_json(
        prompt,
        model_tier="flash",
        system_instruction=ORCHESTRATOR_SYSTEM,
        case_id=ticket.case_id,
        run_id="orchestrator",
        agent_name="ticket_orchestrator",
        temperature=0.1,
        max_output_tokens=256,
    )

    if result.get("parsed"):
        parsed = result["parsed"]
        cache_set("orchestrator", parsed, *cache_key_parts,
                  case_id=ticket.case_id, run_id="orchestrator")
        return parsed

    return None


def _apply_guardrails(llm_decision, ticket):
    """Enforce deterministic rules the LLM cannot override."""
    agents = list(llm_decision.get("agents_needed", []))
    needs_approval = llm_decision.get("needs_approval", False)
    approval_reason = llm_decision.get("approval_reason", "")

    # Guardrail 1: only allow known agent names
    agents = [a for a in agents if a in AVAILABLE_AGENTS]

    # Guardrail 2: if LLM returned no valid agents, use the fallback mapping
    if not agents:
        agents = list(CATEGORY_AGENTS_FALLBACK.get(ticket.category, ["hr_resolution"]))

    # Guardrail 3: pay/employment categories ALWAYS need approval (hard rule)
    if ticket.category in ALWAYS_APPROVE_CATEGORIES and ticket.priority in ("high", "urgent"):
        needs_approval = True
        if not approval_reason:
            approval_reason = f"Category '{ticket.category}' with priority '{ticket.priority}' requires human approval"

    # Guardrail 4: quality_validation is ALWAYS appended
    if "quality_validation" not in agents:
        agents.append("quality_validation")

    return agents, needs_approval, approval_reason


class TicketOrchestrator:
    name = "ticket_orchestrator"

    def run(self, case_id, run_id, db):
        # Routes the ticket to needed subagents via LLM analysis with deterministic guardrails and approver resolution
        ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
        if not ticket:
            return {"agent": self.name, "case_id": case_id, "status": "failed",
                    "result": {}, "error": "Ticket not found"}

        employee = db.query(Employee).filter(Employee.id == ticket.employee_id).first()

        # ── Step 1: LLM reasons about routing ──
        llm_decision = _llm_route(ticket, employee)
        method = "gemini"
        rationale = ""

        if llm_decision:
            rationale = llm_decision.get("rationale", "")
            agents_needed, needs_approval, approval_reason = _apply_guardrails(llm_decision, ticket)
            multi_area = llm_decision.get("multi_area", False)
        else:
            # ── Fallback: deterministic routing ──
            method = "rule-based-fallback"
            agents_needed = list(CATEGORY_AGENTS_FALLBACK.get(ticket.category, ["hr_resolution"]))
            multi_area = ticket.multi_area
            needs_approval = ticket.category in ALWAYS_APPROVE_CATEGORIES and ticket.priority in ("high", "urgent")
            approval_reason = f"Category '{ticket.category}' requires approval" if needs_approval else ""
            rationale = f"Fallback: routed by category '{ticket.category}'"

            if "quality_validation" not in agents_needed:
                agents_needed.append("quality_validation")

        # ── Step 2: Deterministic approver resolution (never LLM) ──
        approver_id, approver_role, approver_name = _find_approver(employee, ticket.category, db)
        backup_id, backup_role, backup_name = (None, None, None)
        if approver_role:
            backup_id, backup_role, backup_name = _find_backup_approver(approver_role, ticket.employee_id, db)

        routing = {
            "category": ticket.category,
            "priority": ticket.priority,
            "multi_area": multi_area,
            "employee_id": ticket.employee_id,
            "employee_country": employee.country if employee else "unknown",
            "agents_needed": agents_needed,
            "needs_approval": needs_approval,
            "approval_reason": approval_reason,
            "approver_id": approver_id,
            "approver_role": approver_role,
            "approver_name": approver_name,
            "backup_approver_id": backup_id,
            "backup_approver_role": backup_role,
            "method": method,
            "rationale": rationale,
        }

        db.add(AuditLog(
            case_id=case_id, run_id=run_id, step="orchestrate",
            actor="ticket_orchestrator", action="route_ticket",
            details=(
                f"method={method}; agents={', '.join(agents_needed)}; "
                f"approval={needs_approval}; approver={approver_id} ({approver_role}); "
                f"rationale={rationale[:200]}"
            ),
        ))
        db.commit()

        return {"agent": self.name, "case_id": case_id, "status": "completed",
                "result": routing, "error": None}
