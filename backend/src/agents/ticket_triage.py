"""Agent 3 — Ticket Triage: classifies tickets, determines priority, detects multi-area.
Uses Gemini Flash for classification with rule-based fallback."""
from datetime import datetime, timezone
from src.database import AuditLog
from src.DatabaseModels import Ticket, Employee
from src.llm import call_gemini_json
from src.cache import cache_get, cache_set

VALID_CATEGORIES = {
    "salary", "leave", "policy", "policy_question", "joining",
    "leaving", "access", "workplace_concern",
}

PRIORITY_RULES = {
    "workplace_concern": "high",
    "leaving": "medium",
    "joining": "medium",
}

AREA_KEYWORDS = {
    "salary": {"salary", "pay", "compensation", "bonus", "payslip", "payroll", "bank"},
    "leave": {"leave", "vacation", "absence", "sick", "holiday", "annual", "maternity", "paternity"},
    "policy": {"policy", "rule", "guideline", "remote", "work from home", "wfh"},
    "access": {"access", "password", "login", "permission", "confluence", "system"},
}

TRIAGE_SYSTEM = """You are an HR ticket triage agent for HireDesk (8,000 employees, US/UK/India).
Classify the ticket and return JSON with these fields:
- category: one of salary, leave, policy, policy_question, joining, leaving, access, workplace_concern
- priority: one of low, medium, high, urgent
- multi_area: true if the ticket spans more than one HR area
- detected_areas: list of areas detected (salary, leave, policy, access)
- reasoning: one sentence explaining your classification"""


class TicketTriage:
    name = "ticket_triage"

    def run(self, case_id, run_id, db):
        # Classifies ticket category, priority, and multi-area flag using Gemini LLM with rule-based fallback
        ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
        if not ticket:
            return {"agent": self.name, "case_id": case_id, "status": "failed",
                    "result": {}, "error": "Ticket not found"}

        cache_key_parts = (ticket.category, ticket.subject or "", (ticket.description or "")[:200])
        cached = cache_get(self.name, *cache_key_parts, case_id=case_id, run_id=run_id)
        if cached:
            classification = cached
            classification["method"] = "cache_hit"
            classification["tokens"] = 0
            classification["cost"] = 0.0
        else:
            prompt = (
                f"Ticket ID: {case_id}\n"
                f"Current category: {ticket.category}\n"
                f"Current priority: {ticket.priority}\n"
                f"Subject: {ticket.subject}\n"
                f"Description: {ticket.description or 'N/A'}\n"
                f"Channel: {ticket.channel}\n"
            )

            llm_result = call_gemini_json(
                prompt,
                model_tier="flash",
                system_instruction=TRIAGE_SYSTEM,
                case_id=case_id,
                run_id=run_id,
                agent_name=self.name,
            )

            if llm_result["parsed"] and not llm_result["error"]:
                classification = self._from_llm(llm_result["parsed"], ticket)
                classification["method"] = "gemini-3.5-flash-lite"
                classification["tokens"] = llm_result["total_tokens"]
                classification["cost"] = llm_result["cost_estimate"]
            else:
                classification = self._from_rules(ticket)
                classification["method"] = "rule-based-fallback"
                classification["llm_error"] = llm_result.get("error")

            cache_set(self.name, classification, *cache_key_parts, case_id=case_id, run_id=run_id)

        recommended = self._recommend_agents(
            classification["category"], classification.get("detected_areas", [])
        )
        classification["recommended_agents"] = recommended

        if (classification["priority"] != ticket.priority
                or classification["multi_area"] != ticket.multi_area
                or classification["category"] != ticket.category):
            ticket.priority = classification["priority"]
            ticket.multi_area = classification["multi_area"]
            ticket.category = classification["category"]

        db.add(AuditLog(
            case_id=case_id, run_id=run_id, step="triage",
            actor="ticket_triage", action="classify",
            details=f"cat={classification['category']} pri={classification['priority']} "
                    f"multi={classification['multi_area']} method={classification['method']}",
        ))
        db.commit()

        return {"agent": self.name, "case_id": case_id, "status": "completed",
                "result": classification, "error": None}

    def _from_llm(self, parsed, ticket):
        # Extracts and validates classification fields from Gemini LLM JSON response
        category = parsed.get("category", ticket.category)
        if category not in VALID_CATEGORIES:
            category = ticket.category if ticket.category in VALID_CATEGORIES else "policy_question"

        priority = parsed.get("priority", ticket.priority)
        if priority not in ("low", "medium", "high", "urgent"):
            priority = ticket.priority

        return {
            "original_category": ticket.category,
            "category": category,
            "original_priority": ticket.priority,
            "priority": priority,
            "multi_area": bool(parsed.get("multi_area", False)),
            "detected_areas": parsed.get("detected_areas", []),
            "reasoning": parsed.get("reasoning", ""),
        }

    def _from_rules(self, ticket):
        # Fallback rule-based classification using keyword matching when LLM is unavailable
        category = ticket.category if ticket.category in VALID_CATEGORIES else "policy_question"
        priority = ticket.priority
        if category in PRIORITY_RULES and priority in ("low", "medium"):
            priority = PRIORITY_RULES[category]
        desc = ((ticket.subject or "") + " " + (ticket.description or "")).lower()
        if "urgent" in desc and priority != "urgent":
            priority = "high"

        detected_areas = set()
        for area, keywords in AREA_KEYWORDS.items():
            if any(kw in desc for kw in keywords):
                detected_areas.add(area)

        return {
            "original_category": ticket.category,
            "category": category,
            "original_priority": ticket.priority,
            "priority": priority,
            "multi_area": len(detected_areas) > 1,
            "detected_areas": list(detected_areas),
            "reasoning": "Rule-based classification",
        }

    def _recommend_agents(self, category, detected_areas):
        # Recommends which specialized subagents should handle this ticket based on category and detected areas
        recommended = []
        areas = set(detected_areas)
        if "salary" in areas or category == "salary":
            recommended.append("payroll_support")
        if "leave" in areas or category == "leave":
            recommended.append("hr_resolution")
        if "policy" in areas or category in ("policy", "policy_question"):
            recommended.append("policy_knowledge")
        if "access" in areas or category == "access":
            recommended.append("employee_info")
        if category in ("joining", "leaving"):
            recommended.extend(["employee_info", "hr_resolution"])
        if category == "workplace_concern":
            recommended.append("employee_info")
        return list(dict.fromkeys(recommended))
