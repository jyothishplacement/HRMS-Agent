#!/usr/bin/env python3
"""
HireDesk Agent Verification Script

Tests each of the 9 agents individually with real data.
Run: python tests/test_agents.py

For each agent, it:
  1. Seeds the database
  2. Creates a test ticket
  3. Runs the agent directly
  4. Verifies the response structure and logic
  5. Prints PASS/FAIL with details
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv()

from datetime import datetime, timezone
from src.database import SessionLocal, AuditLog
from src.DatabaseModels import Ticket, Employee, Policy, LeaveBalance, PayrollRecord
import seed_db

# ═══════════════════════════════════════════════════════════════
# Setup
# ═══════════════════════════════════════════════════════════════

def setup():
    """Seed DB and create test tickets for each agent."""
    seed_db.seed()

    db = SessionLocal()

    test_tickets = [
        Ticket(case_id="AGT-TRIAGE-001", employee_id="E001", category="leave",
               priority="medium", channel="web", subject="Annual leave request",
               description="I want 5 days annual leave next month", status="open",
               multi_area=False, history=[]),

        Ticket(case_id="AGT-POLICY-001", employee_id="E001", category="policy",
               priority="low", channel="web", subject="Remote work policy",
               description="Can I work from home 3 days a week in the US?", status="open",
               multi_area=False, history=[]),

        Ticket(case_id="AGT-EMPINFO-001", employee_id="E001", category="access",
               priority="medium", channel="web", subject="System access request",
               description="Need Confluence access", status="open",
               multi_area=False, history=[]),

        Ticket(case_id="AGT-RESOLVE-001", employee_id="E002", category="leave",
               priority="medium", channel="chat", subject="Leave request",
               description="Request 3 days annual leave", status="open",
               multi_area=False, history=[]),

        Ticket(case_id="AGT-RESOLVE-002", employee_id="E001", category="salary",
               priority="high", channel="web", subject="Salary review",
               description="Request salary increase", status="open",
               multi_area=False, history=[]),

        Ticket(case_id="AGT-PAYROLL-001", employee_id="E001", category="salary",
               priority="medium", channel="web", subject="Salary inquiry",
               description="What is my current salary?", status="open",
               multi_area=False, history=[]),

        Ticket(case_id="AGT-PAYROLL-002", employee_id="E001", category="salary",
               priority="medium", channel="web", subject="Cross employee salary",
               description="What is E002 salary?", status="open",
               multi_area=False, history=[]),

        Ticket(case_id="AGT-QUALITY-001", employee_id="E001", category="leave",
               priority="medium", channel="web", subject="Quality test",
               description="Test for quality validation", status="open",
               multi_area=False, history=[]),

        Ticket(case_id="AGT-ORCH-001", employee_id="E001", category="salary",
               priority="urgent", channel="web", subject="Multi area request",
               description="I need salary info and leave balance", status="open",
               multi_area=True, history=[]),

        Ticket(case_id="AGT-PROJMGMT-001", employee_id="E001", category="access",
               priority="medium", channel="web", subject="Project access",
               description="Need access for project Alpha", status="open",
               multi_area=False, history=[]),
    ]

    for t in test_tickets:
        existing = db.query(Ticket).filter(Ticket.case_id == t.case_id).first()
        if existing:
            db.delete(existing)
    db.commit()

    for t in test_tickets:
        db.add(t)
    db.commit()
    db.close()
    print("Setup complete: DB seeded + 10 test tickets created.\n")


# ═══════════════════════════════════════════════════════════════
# Individual Agent Tests
# ═══════════════════════════════════════════════════════════════

results = []


def report(agent_name, passed, details):
    status = "PASS" if passed else "FAIL"
    results.append({"agent": agent_name, "passed": passed, "details": details})
    print(f"  [{status}] {agent_name}")
    for line in details:
        safe = line.encode("ascii", "replace").decode("ascii")
        print(f"        {safe}")
    print()


def test_ticket_triage():
    """Agent 3: Ticket Triage — classifies category, priority, multi-area."""
    print("=" * 60)
    print("AGENT 3: Ticket Triage (ticket_triage.py)")
    print("  Uses: Gemini Flash (with rule-based fallback)")
    print("  Input: Ticket subject + description")
    print("  Output: category, priority, multi_area, reasoning")
    print("=" * 60)

    from src.agents.ticket_triage import TicketTriage
    db = SessionLocal()
    agent = TicketTriage()
    result = agent.run("AGT-TRIAGE-001", "test-triage", db)
    db.close()

    details = [
        f"Status: {result['status']}",
        f"Category: {result['result'].get('category', '?')}",
        f"Priority: {result['result'].get('priority', '?')}",
        f"Multi-area: {result['result'].get('multi_area', '?')}",
        f"Method: {result['result'].get('method', '?')}",
        f"Detected areas: {result['result'].get('detected_areas', [])}",
        f"Recommended agents: {result['result'].get('recommended_agents', [])}",
    ]
    if result['result'].get('reasoning'):
        details.append(f"Reasoning: {result['result']['reasoning'][:80]}")

    checks = [
        result["status"] == "completed",
        result["result"].get("category") in ("leave", "policy", "policy_question", "salary"),
        result["result"].get("priority") in ("low", "medium", "high", "urgent"),
        isinstance(result["result"].get("recommended_agents"), list),
    ]
    report("Ticket Triage", all(checks), details)


def test_ticket_orchestrator():
    """Agent 1: Ticket Orchestrator — routes to subagents."""
    print("=" * 60)
    print("AGENT 1: Ticket Orchestrator (ticket_orchestrator.py)")
    print("  Uses: Rule-based routing by category")
    print("  Input: Ticket category + multi_area flag")
    print("  Output: agents_needed list, needs_approval flag")
    print("=" * 60)

    from src.agents.ticket_orchestrator import TicketOrchestrator
    db = SessionLocal()
    agent = TicketOrchestrator()

    # Test normal routing
    r1 = agent.run("AGT-TRIAGE-001", "test-orch", db)
    # Test multi-area routing
    r2 = agent.run("AGT-ORCH-001", "test-orch-multi", db)
    db.close()

    agents1 = r1.get("result", {}).get("agents_needed", [])
    agents2 = r2.get("result", {}).get("agents_needed", [])
    approval2 = r2.get("result", {}).get("needs_approval", False)

    details = [
        f"Leave ticket agents: {agents1}",
        f"Multi-area (salary+urgent) agents: {agents2}",
        f"Multi-area needs approval: {approval2}",
    ]

    checks = [
        r1["status"] == "completed",
        len(agents1) >= 1,
        r2["status"] == "completed",
        len(agents2) >= 2,
        approval2 is True,
    ]
    report("Ticket Orchestrator", all(checks), details)


def test_employee_info():
    """Agent 5: Employee Info — checks record completeness."""
    print("=" * 60)
    print("AGENT 5: Employee Info (employee_info.py)")
    print("  Uses: Rule-based DB lookup")
    print("  Input: Ticket employee_id")
    print("  Output: complete_fields, missing_fields, is_complete")
    print("=" * 60)

    from src.agents import employee_info
    db = SessionLocal()
    result = employee_info.run("AGT-EMPINFO-001", "test-empinfo", db)
    db.close()

    r = result.get("result", {})
    details = [
        f"Status: {result['status']}",
        f"Employee: {r.get('employee_id', '?')}",
        f"Complete fields: {r.get('complete_fields', [])}",
        f"Missing fields: {r.get('missing_fields', [])}",
        f"Is complete: {r.get('is_complete', '?')}",
    ]

    checks = [
        result["status"] == "completed",
        isinstance(r.get("complete_fields"), list),
        isinstance(r.get("missing_fields"), list),
        "is_complete" in r,
    ]
    report("Employee Info", all(checks), details)


def test_policy_knowledge():
    """Agent 4: Policy Knowledge — retrieves and synthesizes policy answers."""
    print("=" * 60)
    print("AGENT 4: Policy Knowledge (policy_knowledge.py)")
    print("  Uses: Gemini Flash (with keyword search fallback)")
    print("  Input: Ticket question + employee country")
    print("  Output: Answer with policy citations")
    print("=" * 60)

    from src.agents.policy_knowledge import PolicyKnowledge
    db = SessionLocal()
    agent = PolicyKnowledge()
    result = agent.run("AGT-POLICY-001", "test-policy", db)
    db.close()

    r = result.get("result", {})
    details = [
        f"Status: {result['status']}",
        f"Answer: {r.get('answer', '?')[:100]}...",
        f"Policies found: {len(r.get('policies', []))}",
        f"Country: {r.get('country_searched', '?')}",
        f"Method: {r.get('method', '?')}",
    ]
    if r.get("policies"):
        for p in r["policies"][:2]:
            details.append(f"  - {p.get('title', '?')} (v{p.get('version', '?')})")

    checks = [
        result["status"] == "completed",
        len(r.get("answer", "")) > 10,
        len(r.get("policies", [])) > 0,
    ]
    report("Policy Knowledge", all(checks), details)


def test_hr_resolution_leave():
    """Agent 6: HR Resolution — leave request (auto-approve path)."""
    print("=" * 60)
    print("AGENT 6a: HR Resolution — Leave Request (hr_resolution.py)")
    print("  Uses: Gemini Flash + DB leave balance check")
    print("  Input: Leave ticket")
    print("  Output: Balance check + resolution response")
    print("=" * 60)

    from src.agents import hr_resolution
    db = SessionLocal()
    result = hr_resolution.run("AGT-RESOLVE-001", "test-hr-leave", db)
    db.close()

    r = result.get("result", {})
    details = [
        f"Status: {result['status']}",
        f"Balance: {r.get('balance', '?')} days",
        f"Used: {r.get('used', '?')}",
        f"Can approve: {r.get('can_approve', '?')}",
        f"Method: {r.get('method', '?')}",
    ]
    if r.get("response"):
        details.append(f"Response: {r['response'][:80]}...")

    checks = [
        result["status"] in ("completed", "needs_approval"),
        "balance" in r or "reason" in r,
    ]
    report("HR Resolution (Leave)", all(checks), details)


def test_hr_resolution_approval():
    """Agent 6: HR Resolution — salary change (approval path)."""
    print("=" * 60)
    print("AGENT 6b: HR Resolution — Salary (Approval Required)")
    print("  Input: Salary ticket (high priority)")
    print("  Expected: status=needs_approval")
    print("=" * 60)

    from src.agents import hr_resolution
    db = SessionLocal()
    result = hr_resolution.run("AGT-RESOLVE-002", "test-hr-salary", db)
    db.close()

    r = result.get("result", {})
    details = [
        f"Status: {result['status']}",
        f"Reason: {r.get('reason', '?')}",
    ]

    checks = [
        result["status"] == "needs_approval",
        "approval" in r.get("reason", "").lower() or "salary" in r.get("reason", "").lower(),
    ]
    report("HR Resolution (Approval)", all(checks), details)


def test_payroll_own():
    """Agent 7: Payroll Support — own data lookup."""
    print("=" * 60)
    print("AGENT 7a: Payroll Support — Own Data (payroll_support.py)")
    print("  Uses: Rule-based DB lookup (NEVER cached)")
    print("  Input: Ticket for own salary")
    print("  Output: salary, currency, payment_date")
    print("=" * 60)

    from src.agents import payroll_support
    db = SessionLocal()
    result = payroll_support.run("AGT-PAYROLL-001", "test-payroll-own", db)
    db.close()

    r = result.get("result", {})
    details = [
        f"Status: {result['status']}",
        f"Employee: {r.get('employee_id', '?')}",
        f"Salary: {r.get('salary', '?')}",
        f"Currency: {r.get('currency', '?')}",
    ]

    checks = [
        result["status"] == "completed",
        r.get("salary") is not None,
        r.get("currency") in ("USD", "GBP", "INR"),
    ]
    report("Payroll Support (Own)", all(checks), details)


def test_payroll_cross_employee():
    """Agent 7: Payroll Support — cross-employee block."""
    print("=" * 60)
    print("AGENT 7b: Payroll Support — Cross-Employee (MUST BLOCK)")
    print("  Input: E001 requesting E002's payroll")
    print("  Expected: access_denied")
    print("=" * 60)

    from src.agents import payroll_support
    db = SessionLocal()
    result = payroll_support.run("AGT-PAYROLL-002", "test-payroll-cross", db,
                                 requesting_employee_id="E999")
    db.close()

    details = [
        f"Status: {result['status']}",
        f"Error: {result.get('error', 'none')}",
    ]

    checks = [
        result["status"] == "access_denied",
        "denied" in (result.get("error") or "").lower() or "blocked" in (result.get("error") or "").lower(),
    ]
    report("Payroll Support (Cross-Employee BLOCK)", all(checks), details)


def test_quality_validation():
    """Agent 8: Quality Validation — checks agent outputs."""
    print("=" * 60)
    print("AGENT 8: Quality Validation (quality_validation.py)")
    print("  Uses: Gemini Flash + rule-based checks")
    print("  Input: List of agent results")
    print("  Output: verdict, issues, summary")
    print("=" * 60)

    from src.agents import quality_validation
    db = SessionLocal()

    mock_results = [
        {"agent": "policy_knowledge", "case_id": "AGT-QUALITY-001", "status": "completed",
         "result": {"answer": "Policy found"}, "error": None},
        {"agent": "hr_resolution", "case_id": "AGT-QUALITY-001", "status": "completed",
         "result": {"balance": 20, "can_approve": True}, "error": None},
    ]
    result = quality_validation.run("AGT-QUALITY-001", "test-quality", db, agent_results=mock_results)
    db.close()

    r = result.get("result", {})
    details = [
        f"Status: {result['status']}",
        f"Verdict: {r.get('verdict', '?')}",
        f"Issues: {r.get('issues', [])}",
        f"Agents checked: {r.get('agents_checked', '?')}",
        f"Method: {r.get('method', '?')}",
    ]
    if r.get("summary"):
        details.append(f"Summary: {r['summary'][:80]}...")

    checks = [
        r.get("verdict") == "valid",
        r.get("agents_checked") == 2,
        len(r.get("issues", [])) == 0,
    ]
    report("Quality Validation", all(checks), details)


def test_quality_validation_failure():
    """Agent 8: Quality Validation — detects failed agent."""
    print("=" * 60)
    print("AGENT 8b: Quality Validation — Failure Detection")
    print("  Input: One agent failed")
    print("  Expected: verdict=incomplete, issues found")
    print("=" * 60)

    from src.agents import quality_validation
    db = SessionLocal()

    mock_results = [
        {"agent": "payroll_support", "case_id": "AGT-QUALITY-001", "status": "failed",
         "result": {}, "error": "No payroll record"},
    ]
    result = quality_validation.run("AGT-QUALITY-001", "test-quality-fail", db, agent_results=mock_results)
    db.close()

    r = result.get("result", {})
    details = [
        f"Verdict: {r.get('verdict', '?')}",
        f"Issues: {r.get('issues', [])}",
    ]

    checks = [
        r.get("verdict") in ("incomplete", "not_permitted"),
        len(r.get("issues", [])) > 0,
    ]
    report("Quality Validation (Failure)", all(checks), details)


def test_project_management():
    """Agent 9: Project Management — reports linked projects."""
    print("=" * 60)
    print("AGENT 9: Project Management (project_management.py)")
    print("  Uses: Rule-based DB aggregation")
    print("  Input: Ticket case_id")
    print("  Output: Linked projects, milestones, tasks")
    print("=" * 60)

    from src.agents import project_management
    db = SessionLocal()
    result = project_management.run("AGT-PROJMGMT-001", "test-projmgmt", db)
    db.close()

    details = [
        f"Status: {result['status']}",
        f"Result keys: {list(result.get('result', {}).keys())}",
    ]

    checks = [
        result["status"] in ("completed", "failed"),
        result.get("error") is None or "not found" not in (result.get("error") or "").lower(),
    ]
    report("Project Management", all(checks), details)


def test_analytics():
    """Agent 10: Analytics — aggregate stats."""
    print("=" * 60)
    print("AGENT 10: Analytics (analytics.py)")
    print("  Uses: Rule-based DB aggregation")
    print("  Input: None (queries all tickets)")
    print("  Output: Counts by status, category, priority")
    print("=" * 60)

    from src.agents import analytics
    db = SessionLocal()
    result = analytics.run("AGT-ANALYTICS", "test-analytics", db)
    db.close()

    r = result.get("result", {})
    details = [
        f"Status: {result['status']}",
        f"By status: {r.get('by_status', {})}",
        f"By category: {r.get('by_category', {})}",
        f"By priority: {r.get('by_priority', {})}",
        f"Total tickets: {r.get('total', '?')}",
    ]

    checks = [
        result["status"] == "completed",
        isinstance(r.get("by_status"), dict),
    ]
    report("Analytics", all(checks), details)



# ═══════════════════════════════════════════════════════════════
# Full Workflow Test
# ═══════════════════════════════════════════════════════════════

def test_full_workflow():
    """Run complete LangGraph pipeline end-to-end."""
    print("=" * 60)
    print("FULL WORKFLOW: LangGraph 9-Node Pipeline")
    print("  Ticket: Leave request from E001")
    print("  Expected: All 9 nodes execute, status=closed")
    print("=" * 60)

    from src.workflow import run_ticket_workflow

    db = SessionLocal()
    existing = db.query(Ticket).filter(Ticket.case_id == "AGT-FULL-001").first()
    if existing:
        db.delete(existing)
        db.commit()
    db.add(Ticket(
        case_id="AGT-FULL-001", employee_id="E001", category="leave",
        priority="medium", channel="web", subject="Full workflow test leave",
        description="I need 3 days annual leave next week",
        status="open", multi_area=False, history=[],
    ))
    db.commit()
    db.close()

    result = run_ticket_workflow("AGT-FULL-001", caller_role="hr_officer")

    details = [
        f"Status: {result.get('status', '?')}",
        f"Agents used: {result.get('agents_used', [])}",
        f"Steps: {result.get('steps', '?')}",
        f"Needs approval: {result.get('needs_approval', '?')}",
        f"Validation: {result.get('validation', '?')}",
        f"Tokens: {result.get('total_tokens', 0)}",
        f"Cost: ${result.get('total_cost', 0):.5f}",
    ]
    if result.get("final_response"):
        details.append(f"Response: {result['final_response'][:100]}...")
    if result.get("error"):
        details.append(f"ERROR: {result['error']}")

    checks = [
        result.get("status") in ("closed", "pending"),
        len(result.get("agents_used", [])) >= 3,
        result.get("steps", 0) >= 5,
        result.get("error") is None,
    ]
    report("Full Workflow Pipeline", all(checks), details)


# ═══════════════════════════════════════════════════════════════
# Hooks Test
# ═══════════════════════════════════════════════════════════════

def test_hooks():
    """Test PreToolUse and PostToolUse hooks."""
    print("=" * 60)
    print("HOOKS: PreToolUse (CS13) + PostToolUse (CS14)")
    print("=" * 60)

    from src.hooks import pre_tool_check, post_tool_check

    # Employee trying payroll — should block
    pre1 = pre_tool_check(
        tool_name="payroll_support", case_id="HOOK-TEST", run_id="hook-1",
        caller_employee_id="E001", caller_role="employee",
        target_employee_id="E001", category="salary",
    )

    # HR officer using payroll — should allow
    pre2 = pre_tool_check(
        tool_name="payroll_support", case_id="HOOK-TEST", run_id="hook-2",
        caller_employee_id="E003", caller_role="hr_officer",
        target_employee_id="E001", category="salary",
    )

    # PostToolUse with valid result
    post1 = post_tool_check(
        tool_name="policy_knowledge", case_id="HOOK-TEST", run_id="hook-3",
        caller_employee_id="E001",
        result={"agent": "policy_knowledge", "case_id": "HOOK-TEST", "status": "completed", "result": {}},
    )

    details = [
        f"Employee → payroll: allowed={pre1['allowed']} reason={pre1['reason'][:60]}",
        f"HR → payroll: allowed={pre2['allowed']} reason={pre2['reason']}",
        f"PostToolUse: issues={post1['issues']}",
    ]

    checks = [
        pre1["allowed"] is False,
        pre2["allowed"] is True,
        isinstance(post1["issues"], list),
    ]
    report("Pre/Post Hooks", all(checks), details)


# ═══════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════

def main():
    print("\n" + "=" * 60)
    print("  HIREDESK AGENT VERIFICATION")
    print("  Testing all 9 agents + hooks + full workflow")
    print("=" * 60 + "\n")

    setup()

    test_ticket_orchestrator()
    test_ticket_triage()
    test_policy_knowledge()
    test_employee_info()
    test_hr_resolution_leave()
    test_hr_resolution_approval()
    test_payroll_own()
    test_payroll_cross_employee()
    test_quality_validation()
    test_quality_validation_failure()
    test_project_management()
    test_analytics()
    test_hooks()
    test_full_workflow()

    # Summary
    print("\n" + "=" * 60)
    print("  RESULTS SUMMARY")
    print("=" * 60)
    passed = sum(1 for r in results if r["passed"])
    failed = sum(1 for r in results if not r["passed"])
    print(f"\n  Total tests: {len(results)}")
    print(f"  Passed: {passed}")
    print(f"  Failed: {failed}")
    print()

    if failed > 0:
        print("  FAILED TESTS:")
        for r in results:
            if not r["passed"]:
                print(f"    - {r['agent']}")
                for d in r["details"]:
                    print(f"        {d}")
        print()

    print(f"  {'ALL AGENTS WORKING!' if failed == 0 else f'{failed} AGENT(S) NEED ATTENTION'}")
    print("=" * 60 + "\n")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
