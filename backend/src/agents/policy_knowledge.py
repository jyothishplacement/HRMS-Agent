"""Agent 4 — Policy Knowledge: retrieves approved HR policies and uses Gemini Pro
to synthesize a human-readable answer. Falls back to keyword search if LLM fails."""
from datetime import datetime, timezone
from src.database import AuditLog
from src.DatabaseModels import Ticket, Employee, Policy
from src.llm import call_gemini
from src.cache import cache_get, cache_set

CATEGORY_MAP = {
    "leave": "leave",
    "salary": "salary",
    "policy": None,
    "policy_question": None,
    "access": None,
    "joining": None,
    "leaving": None,
    "workplace_concern": None,
}

POLICY_SYSTEM = """You are an HR policy advisor for HireDesk.
You answer employee questions using ONLY the approved policies provided below.
Rules:
- Cite the policy title and version for every claim
- If no policy covers the question, say "No approved policy found for this question"
- Never make promises about pay, promotions or employment status
- Keep the answer under 200 words
- Be professional and empathetic"""


class PolicyKnowledge:
    name = "policy_knowledge"

    def run(self, case_id, run_id, db):
        # Retrieves matching HR policies and synthesizes a cited answer using Gemini LLM
        ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
        if not ticket:
            return {"agent": self.name, "case_id": case_id, "status": "failed",
                    "result": {}, "error": "Ticket not found"}

        employee = db.query(Employee).filter(Employee.id == ticket.employee_id).first()
        country = employee.country if employee else "all"

        query_text = ((ticket.subject or "") + " " + (ticket.description or "")).lower()
        policy_category = CATEGORY_MAP.get(ticket.category)

        cache_key_parts = (query_text[:200], country, policy_category or "all")
        cached = cache_get(self.name, *cache_key_parts, case_id=case_id, run_id=run_id)
        if cached:
            result = cached
            result["method"] = "cache_hit"
            result["tokens"] = 0
            result["cost"] = 0.0
        else:
            policies = self._retrieve_policies(db, query_text, country, policy_category)
            citations = self._build_citations(policies)

            if not citations:
                result = {
                    "answer": "No approved policy found for this question.",
                    "policies": [],
                    "country_searched": country,
                    "category_searched": policy_category or "all",
                    "method": "no_match",
                }
            else:
                answer = self._synthesize_answer(
                    ticket, citations, country, case_id, run_id
                )
                result = {
                    "answer": answer["text"],
                    "policies": [{k: v for k, v in c.items() if k != "full_body"} for c in citations],
                    "country_searched": country,
                    "category_searched": policy_category or "all",
                    "method": answer["method"],
                    "tokens": answer.get("tokens", 0),
                    "cost": answer.get("cost", 0.0),
                }

            cache_set(self.name, result, *cache_key_parts, case_id=case_id, run_id=run_id)

        db.add(AuditLog(
            case_id=case_id, run_id=run_id, step="policy_lookup",
            actor="policy_knowledge", action="search_policies",
            details=f"Found {len(citations)} policies for country={country} "
                    f"cat={policy_category} method={result['method']}",
        ))
        db.commit()

        return {"agent": self.name, "case_id": case_id, "status": "completed",
                "result": result, "error": None}

    def _retrieve_policies(self, db, query_text, country, policy_category):
        # Searches the policy database by keyword relevance, filtered by country and category
        keywords = set(query_text.split()) - {
            "i", "a", "the", "is", "my", "me", "to", "and", "or", "for",
            "of", "in", "on", "at", "do", "can", "how", "what", "when",
            "about", "this", "that", "with", "it", "be", "am", "are",
            "have", "has", "not", "no", "would", "like", "need", "want",
        }

        q = db.query(Policy)
        if policy_category:
            q = q.filter(Policy.category == policy_category)
        q = q.filter(Policy.country.in_([country, "all"]))
        all_policies = q.all()

        matched = []
        for p in all_policies:
            searchable = (p.title + " " + p.body).lower()
            score = sum(1 for kw in keywords if kw in searchable)
            if score > 0:
                matched.append((score, p))

        matched.sort(key=lambda x: x[0], reverse=True)
        return matched[:5]

    def _build_citations(self, matched_policies):
        # Builds citation objects with title, version, excerpt, and relevance score from matched policies
        citations = []
        for score, p in matched_policies:
            citations.append({
                "policy_id": p.id,
                "title": p.title,
                "version": p.version,
                "effective_date": p.effective_date,
                "body_excerpt": p.body[:300] + "..." if len(p.body) > 300 else p.body,
                "full_body": p.body,
                "relevance_score": score,
            })
        return citations

    def _synthesize_answer(self, ticket, citations, country, case_id, run_id):
        # Calls Gemini LLM to generate a human-readable policy answer from retrieved citations
        policy_context = "\n\n".join(
            f"Policy: {c['title']} (v{c['version']}, effective {c['effective_date']})\n{c['full_body']}"
            for c in citations
        )

        prompt = (
            f"Employee question: {ticket.subject}\n"
            f"Details: {ticket.description or 'N/A'}\n"
            f"Employee country: {country}\n\n"
            f"Approved policies:\n{policy_context}\n\n"
            f"Answer the employee's question using only these policies."
        )

        llm_result = call_gemini(
            prompt,
            model_tier="pro",
            system_instruction=POLICY_SYSTEM,
            case_id=case_id,
            run_id=run_id,
            agent_name=self.name,
            max_output_tokens=512,
        )

        if llm_result["text"] and not llm_result["error"]:
            return {
                "text": llm_result["text"],
                "method": "gemini-3.5-flash-lite",
                "tokens": llm_result["total_tokens"],
                "cost": llm_result["cost_estimate"],
            }

        summary = f"Found {len(citations)} matching policies: "
        summary += ", ".join(c["title"] for c in citations[:3])
        return {"text": summary, "method": "rule-based-fallback"}
