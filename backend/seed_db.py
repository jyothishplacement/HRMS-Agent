"""Seed the SQLite database with sample data for the HireDesk prototype."""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from datetime import datetime, date, timedelta, timezone
from src.database import engine, SessionLocal, Base
from src.DatabaseModels import (
    Employee, Policy, LeaveBalance, PayrollRecord,
    Ticket, Project, Milestone, Task, Subtask, Approval,
)
from src.auth import hash_password


def seed():
    # Drops and recreates all tables, then populates them with sample employees, policies, tickets, and projects
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # ---- Employees (11 across 3 countries, all 5 roles) ----
    # Default passwords: employee ID in lowercase (e.g., E001 -> "e001")
    employees = [
        Employee(id="E001", name="Alice Johnson", department="Engineering", manager_id="M001", country="US", role="employee", password_hash=hash_password("e001")),
        Employee(id="E002", name="Bob Smith", department="Engineering", manager_id="M001", country="US", role="employee", password_hash=hash_password("e002")),
        Employee(id="E003", name="Carol Davis", department="HR", manager_id="M002", country="UK", role="hr_officer", password_hash=hash_password("e003")),
        Employee(id="E004", name="David Lee", department="Finance", manager_id="M002", country="India", role="employee", password_hash=hash_password("e004")),
        Employee(id="E005", name="Emma Wilson", department="Finance", manager_id="M002", country="India", role="employee", password_hash=hash_password("e005")),
        Employee(id="M001", name="Frank Miller", department="Engineering", manager_id=None, country="US", role="manager", password_hash=hash_password("m001")),
        Employee(id="M002", name="Grace Chen", department="HR", manager_id=None, country="UK", role="manager", password_hash=hash_password("m002")),
        Employee(id="HR001", name="Hannah Brooks", department="HR", manager_id="M002", country="UK", role="hr_officer", password_hash=hash_password("hr001")),
        Employee(id="HR002", name="Ian Clarke", department="HR", manager_id="M002", country="India", role="hr_officer", password_hash=hash_password("hr002")),
        Employee(id="PAY001", name="James Wright", department="Finance", manager_id="M002", country="UK", role="payroll_officer", password_hash=hash_password("pay001")),
        Employee(id="HR003", name="Sarah Turner", department="HR", manager_id="M001", country="US", role="hr_officer", password_hash=hash_password("hr003")),
        Employee(id="PAY002", name="Ravi Patel", department="Finance", manager_id="M002", country="India", role="payroll_officer", password_hash=hash_password("pay002")),
        Employee(id="admin", name="System Admin", department="IT", manager_id=None, country="US", role="admin", password_hash=hash_password("admin123")),
    ]
    db.add_all(employees)

    # ---- Policies (8 covering leave, salary, remote work, payroll, workplace) ----
    policies = [
        Policy(id="POL-001", title="Annual Leave Policy",
               body="Employees are entitled to 25 days of annual leave per calendar year. Leave must be requested at least 5 working days in advance. Maximum carry-over: 5 days. Unused leave beyond carry-over is forfeited.",
               category="leave", country="all", version="2024.1", effective_date="2024-01-01"),
        Policy(id="POL-002", title="Sick Leave Policy",
               body="Employees must report sickness on the first day. Self-certification for up to 3 days. Medical certificate required for absences exceeding 3 consecutive days. Up to 10 paid sick days per year.",
               category="leave", country="all", version="2024.1", effective_date="2024-01-01"),
        Policy(id="POL-003", title="Salary Review Policy",
               body="Salary reviews occur annually in January. Increases based on performance rating: Exceptional (8-10%), Good (4-6%), Meets (1-3%). No increases below Meets rating. All changes require manager and HR approval.",
               category="salary", country="all", version="2024.1", effective_date="2024-01-01"),
        Policy(id="POL-004", title="Remote Work Policy (US)",
               body="US employees may request up to 2 days per week remote work. Requests must be approved by manager and HR. Equipment stipend of $500 provided annually.",
               category="policy", country="US", version="2024.1", effective_date="2024-03-01"),
        Policy(id="POL-005", title="Remote Work Policy (India)",
               body="India employees may request up to 1 day per week remote work. Approval required from team lead. Different equipment rules apply per local office policy.",
               category="policy", country="India", version="2024.1", effective_date="2024-03-01"),
        Policy(id="POL-006", title="Bank Details Update Policy",
               body="Employees can update bank details via the web form. Changes require HR verification within 2 working days. Old details remain active until new details confirmed. Payroll officer must validate.",
               category="payroll", country="all", version="2024.1", effective_date="2024-01-01"),
        Policy(id="POL-007", title="Workplace Conduct Policy",
               body="All employees must maintain professional conduct. Harassment, bullying, and discrimination are strictly prohibited. Reports can be made anonymously. All complaints are investigated within 5 working days.",
               category="workplace_concern", country="all", version="2024.1", effective_date="2024-01-01"),
        Policy(id="POL-008", title="Onboarding Policy",
               body="New employees must complete onboarding within first 2 weeks. Includes IT setup, compliance training, team introduction, and benefits enrollment. Manager assigns onboarding buddy.",
               category="joining", country="all", version="2024.1", effective_date="2024-01-01"),
    ]
    db.add_all(policies)

    # ---- Leave Balances (all employees) ----
    leave_records = [
        LeaveBalance(employee_id="E001", leave_type="annual", balance=20, used=5, entitlement=25, year=2026),
        LeaveBalance(employee_id="E001", leave_type="sick", balance=8, used=2, entitlement=10, year=2026),
        LeaveBalance(employee_id="E002", leave_type="annual", balance=17, used=8, entitlement=25, year=2026),
        LeaveBalance(employee_id="E002", leave_type="sick", balance=7, used=3, entitlement=10, year=2026),
        LeaveBalance(employee_id="E003", leave_type="annual", balance=25, used=0, entitlement=25, year=2026),
        LeaveBalance(employee_id="E003", leave_type="sick", balance=10, used=0, entitlement=10, year=2026),
        LeaveBalance(employee_id="E004", leave_type="annual", balance=17, used=3, entitlement=20, year=2026),
        LeaveBalance(employee_id="E004", leave_type="sick", balance=9, used=1, entitlement=10, year=2026),
        LeaveBalance(employee_id="E005", leave_type="annual", balance=15, used=5, entitlement=20, year=2026),
        LeaveBalance(employee_id="E005", leave_type="sick", balance=8, used=2, entitlement=10, year=2026),
        LeaveBalance(employee_id="M001", leave_type="annual", balance=22, used=3, entitlement=25, year=2026),
        LeaveBalance(employee_id="M001", leave_type="sick", balance=10, used=0, entitlement=10, year=2026),
        LeaveBalance(employee_id="M002", leave_type="annual", balance=20, used=5, entitlement=25, year=2026),
        LeaveBalance(employee_id="M002", leave_type="sick", balance=9, used=1, entitlement=10, year=2026),
        LeaveBalance(employee_id="HR001", leave_type="annual", balance=23, used=2, entitlement=25, year=2026),
        LeaveBalance(employee_id="HR001", leave_type="sick", balance=10, used=0, entitlement=10, year=2026),
        LeaveBalance(employee_id="HR002", leave_type="annual", balance=21, used=4, entitlement=25, year=2026),
        LeaveBalance(employee_id="HR002", leave_type="sick", balance=8, used=2, entitlement=10, year=2026),
        LeaveBalance(employee_id="PAY001", leave_type="annual", balance=24, used=1, entitlement=25, year=2026),
        LeaveBalance(employee_id="PAY001", leave_type="sick", balance=10, used=0, entitlement=10, year=2026),
    ]
    db.add_all(leave_records)

    # ---- Payroll (all employees) ----
    payroll = [
        PayrollRecord(employee_id="E001", salary="$85,000", currency="USD", payment_date="2026-01-15"),
        PayrollRecord(employee_id="E002", salary="$78,000", currency="USD", payment_date="2026-01-15"),
        PayrollRecord(employee_id="E003", salary="\u00a352,000", currency="GBP", payment_date="2026-01-25"),
        PayrollRecord(employee_id="E004", salary="\u20b97,50,000", currency="INR", payment_date="2026-01-28"),
        PayrollRecord(employee_id="E005", salary="\u20b97,00,000", currency="INR", payment_date="2026-01-28"),
        PayrollRecord(employee_id="M001", salary="$120,000", currency="USD", payment_date="2026-01-15"),
        PayrollRecord(employee_id="M002", salary="\u00a375,000", currency="GBP", payment_date="2026-01-25"),
        PayrollRecord(employee_id="HR001", salary="\u00a348,000", currency="GBP", payment_date="2026-01-25"),
        PayrollRecord(employee_id="HR002", salary="\u20b96,50,000", currency="INR", payment_date="2026-01-28"),
        PayrollRecord(employee_id="PAY001", salary="\u00a355,000", currency="GBP", payment_date="2026-01-25"),
    ]
    db.add_all(payroll)

    # ---- Projects (3 with milestones and tasks) ----
    now = datetime.now(timezone.utc)
    p1 = Project(name="HR System Migration", owner="M002", description="Migrate legacy HR system to HireDesk",
                 status="active", country="all", start_date=date(2026, 10, 1), end_date=date(2027, 3, 31))
    p2 = Project(name="Employee Onboarding Revamp", owner="E003", description="Redesign onboarding process for new hires",
                 status="active", country="UK", start_date=date(2026, 11, 1), end_date=date(2027, 2, 28))
    p3 = Project(name="Payroll Automation", owner="PAY001", description="Automate monthly payroll processing across regions",
                 status="on_hold", country="all", start_date=date(2026, 12, 1), end_date=date(2027, 6, 30))
    db.add_all([p1, p2, p3])
    db.flush()

    # Milestones
    m1 = Milestone(project_id=p1.id, name="Requirements gathering", due_date=date(2026, 11, 15), status="completed",
                   deliverables="Requirements document, stakeholder sign-off")
    m2 = Milestone(project_id=p1.id, name="Data migration", due_date=date(2027, 1, 15), status="in_progress",
                   deliverables="Employee data migrated, validation report")
    m3 = Milestone(project_id=p1.id, name="Go-live", due_date=date(2027, 3, 1), status="pending",
                   deliverables="System live, training complete")
    m4 = Milestone(project_id=p2.id, name="Process mapping", due_date=date(2026, 12, 1), status="completed",
                   deliverables="Current vs future state process map")
    m5 = Milestone(project_id=p2.id, name="New portal launch", due_date=date(2027, 2, 1), status="pending",
                   deliverables="Onboarding portal live")
    m6 = Milestone(project_id=p3.id, name="Vendor selection", due_date=date(2027, 1, 15), status="pending",
                   deliverables="Selected payroll vendor, contract signed")
    db.add_all([m1, m2, m3, m4, m5, m6])
    db.flush()

    # Tasks
    tasks = [
        Task(project_id=p1.id, name="Map legacy data schema", owner="E001", priority="high", status="completed",
             due_date=date(2026, 11, 10)),
        Task(project_id=p1.id, name="Build ETL pipeline", owner="E002", priority="high", status="in_progress",
             due_date=date(2027, 1, 5)),
        Task(project_id=p1.id, name="Validate migrated records", owner="E003", priority="medium", status="pending",
             due_date=date(2027, 1, 20)),
        Task(project_id=p1.id, name="User acceptance testing", owner="M001", priority="high", status="pending",
             due_date=date(2027, 2, 15)),
        Task(project_id=p1.id, name="Training sessions", owner="HR001", priority="medium", status="pending",
             due_date=date(2027, 2, 28)),
        Task(project_id=p2.id, name="Interview hiring managers", owner="E003", priority="medium", status="completed",
             due_date=date(2026, 11, 20)),
        Task(project_id=p2.id, name="Design new onboarding checklist", owner="HR001", priority="high", status="in_progress",
             due_date=date(2027, 1, 10)),
        Task(project_id=p2.id, name="Build onboarding portal", owner="E001", priority="high", status="pending",
             due_date=date(2027, 1, 30)),
        Task(project_id=p3.id, name="Evaluate payroll vendors", owner="PAY001", priority="high", status="pending",
             due_date=date(2027, 1, 10)),
        Task(project_id=p3.id, name="Define automation rules", owner="PAY001", priority="medium", status="pending",
             due_date=date(2027, 2, 15)),
    ]
    db.add_all(tasks)
    db.flush()

    # Subtasks
    subtasks = [
        Subtask(milestone_id=m2.id, name="Export legacy employee data", owner="E002", status="completed",
                due_date=date(2026, 12, 15)),
        Subtask(milestone_id=m2.id, name="Transform data to new schema", owner="E002", status="in_progress",
                due_date=date(2027, 1, 5)),
        Subtask(milestone_id=m2.id, name="Load data into HireDesk DB", owner="E001", status="blocked",
                due_date=date(2027, 1, 10), blocked_reason="Waiting for schema transform to complete",
                blocked_by="Transform data to new schema"),
        Subtask(milestone_id=m5.id, name="Design portal wireframes", owner="HR001", status="completed",
                due_date=date(2026, 12, 20)),
        Subtask(milestone_id=m5.id, name="Implement portal backend", owner="E001", status="pending",
                due_date=date(2027, 1, 20)),
    ]
    db.add_all(subtasks)

    # ---- Sample Tickets (across categories) ----
    sample_tickets = [
        Ticket(case_id="HRT-20261215-SAMPLE1", employee_id="E001", category="leave", priority="medium",
               status="closed", channel="chat", subject="Annual leave request for Christmas",
               description="I'd like to take Dec 23-27 off for the holidays.",
               owner="M001",
               response="Your leave request has been approved. Policy Knowledge Agent confirmed 5 working days advance notice met. HR Resolution Agent verified 20 days balance remaining.",
               due_date=now + timedelta(days=5), created_at=now - timedelta(days=14), closed_at=now - timedelta(days=12),
               history=[{"action": "created", "at": (now - timedelta(days=14)).isoformat()},
                        {"action": "assigned", "to": "M001", "to_name": "Frank Miller", "to_role": "Manager", "at": (now - timedelta(days=14)).isoformat()},
                        {"action": "approved", "by": "M001", "reason": "Leave balance sufficient", "at": (now - timedelta(days=13)).isoformat()},
                        {"action": "workflow_closed", "agents_used": ["triage", "policy_knowledge", "hr_resolution", "quality_validation"], "at": (now - timedelta(days=12)).isoformat()}]),
        Ticket(case_id="HRT-20261220-SAMPLE2", employee_id="E002", category="salary", priority="high",
               status="pending", channel="web", subject="Salary discrepancy in December payslip",
               description="My payslip shows less than expected. I think the bonus was not included.",
               owner="PAY001",
               due_date=now + timedelta(days=3), created_at=now - timedelta(days=9),
               history=[{"action": "created", "at": (now - timedelta(days=9)).isoformat()},
                        {"action": "assigned", "to": "PAY001", "to_name": "James Wright", "to_role": "Payroll Officer", "at": (now - timedelta(days=9)).isoformat()},
                        {"action": "approval_required", "reason": "Salary category requires human approval", "at": (now - timedelta(days=9)).isoformat()}]),
        Ticket(case_id="HRT-20261222-SAMPLE3", employee_id="E004", category="policy_question", priority="low",
               status="closed", channel="chat", subject="Remote work policy for India office",
               description="Can I work from home? What is the policy for India employees?",
               owner="HR002",
               response="Policy Knowledge Agent found Remote Work Policy (India) v2024.1: India employees may request up to 1 day per week remote work. Approval required from team lead.",
               due_date=now + timedelta(days=5), created_at=now - timedelta(days=7), closed_at=now - timedelta(days=7),
               history=[{"action": "created", "at": (now - timedelta(days=7)).isoformat()},
                        {"action": "assigned", "to": "HR002", "to_name": "Ian Clarke", "to_role": "HR Officer", "at": (now - timedelta(days=7)).isoformat()},
                        {"action": "workflow_closed", "agents_used": ["triage", "policy_knowledge", "quality_validation"], "at": (now - timedelta(days=7)).isoformat()}]),
        Ticket(case_id="HRT-20261225-SAMPLE4", employee_id="E005", category="workplace_concern", priority="high",
               status="pending", channel="web", subject="Unfair treatment by team lead",
               description="I feel I am being given more work than others and not being recognized.",
               owner="HR002",
               due_date=now + timedelta(days=2), created_at=now - timedelta(days=4),
               history=[{"action": "created", "at": (now - timedelta(days=4)).isoformat()},
                        {"action": "assigned", "to": "HR002", "to_name": "Ian Clarke", "to_role": "HR Officer", "at": (now - timedelta(days=4)).isoformat()},
                        {"action": "escalated_to_human", "at": (now - timedelta(days=4)).isoformat()}]),
        Ticket(case_id="HRT-20261228-SAMPLE5", employee_id="E001", category="joining", priority="medium",
               status="closed", channel="chat", subject="Missing equipment from onboarding",
               description="I joined 3 months ago and still haven't received my monitor.",
               owner="HR003",
               response="Employee Info Agent confirmed record complete. HR Resolution Agent created follow-up with IT. Ticket Triage Agent classified as joining/medium priority.",
               due_date=now + timedelta(days=5), created_at=now - timedelta(days=1), closed_at=now,
               history=[{"action": "created", "at": (now - timedelta(days=1)).isoformat()},
                        {"action": "workflow_closed", "agents_used": ["triage", "employee_info", "hr_resolution", "quality_validation"], "at": now.isoformat()}]),
    ]
    db.add_all(sample_tickets)

    # ---- Sample Audit Logs (realistic workflow events) ----
    from src.database import AuditLog
    import json
    sample_logs = []
    for ticket in sample_tickets:
        base_time = ticket.created_at or now
        run_id = f"seed-run-{ticket.case_id}"
        steps = [
            (0, "intake", "system", "case_loaded", f"employee={ticket.employee_id} category={ticket.category}"),
            (2, "triage", "ticket_triage", "classify", f"cat={ticket.category} pri={ticket.priority} multi=False method=gemini-3.5-flash-lite"),
            (3, "ticket_triage", "gemini", "llm_call", json.dumps({"model": "gemini-3.5-flash-lite", "input_tokens": 150, "output_tokens": 80, "cost": 0.000035, "latency_ms": 450, "error": None})),
            (5, "EmployeeInformationAgent", "agent", "employee_info_check", f"complete=6 missing=0"),
            (7, "orchestrate", "ticket_orchestrator", "route_ticket", f"method=gemini; agents=policy_knowledge, hr_resolution; approval=False; approver=None"),
            (8, "ticket_orchestrator", "gemini", "llm_call", json.dumps({"model": "gemini-3.5-flash-lite", "input_tokens": 200, "output_tokens": 90, "cost": 0.000040, "latency_ms": 380, "error": None})),
            (10, "PreToolUse", "hook", "PreToolUse:hr_resolution:allow", "passed"),
            (12, "hr_resolution", "agent", "resolution", f"Resolved {ticket.category} ticket"),
            (14, "PostToolUse", "hook", "PostToolUse:hr_resolution:allow", json.dumps({"issues": [], "sanitized_result": {}})),
            (16, "PreToolUse", "hook", "PreToolUse:policy_knowledge:allow", "passed"),
            (18, "policy_knowledge", "agent", "search_policies", f"Found 2 policies for country=all"),
            (19, "policy_knowledge", "gemini", "llm_call", json.dumps({"model": "gemini-3.5-flash-lite", "input_tokens": 250, "output_tokens": 120, "cost": 0.000055, "latency_ms": 520, "error": None})),
            (20, "PostToolUse", "hook", "PostToolUse:policy_knowledge:allow", json.dumps({"issues": [], "sanitized_result": {}})),
            (22, "validate", "quality_validation", "validation", f"verdict=valid issues=0"),
            (23, "quality_validation", "gemini", "llm_call", json.dumps({"model": "gemini-3.5-flash-lite", "input_tokens": 180, "output_tokens": 70, "cost": 0.000030, "latency_ms": 310, "error": None})),
            (25, "synthesize", "system", "synthesized", f"method=gemini-3.5-flash-lite tokens=275 agents=triage, employee_info, hr_resolution, policy_knowledge, quality_validation"),
            (26, "synthesize", "gemini", "llm_call", json.dumps({"model": "gemini-3.5-flash-lite", "input_tokens": 300, "output_tokens": 150, "cost": 0.000068, "latency_ms": 480, "error": None})),
            (28, "close", "system", f"case_{ticket.status}", json.dumps({"agents": ["triage", "employee_info", "hr_resolution", "policy_knowledge", "quality_validation"], "validation": "valid"})),
        ]
        for offset_s, step, actor, action, details in steps:
            sample_logs.append(AuditLog(
                case_id=ticket.case_id, run_id=run_id,
                step=step, actor=actor, action=action, details=details,
                timestamp=base_time + timedelta(seconds=offset_s),
            ))
    db.add_all(sample_logs)

    db.commit()

    # Print summary
    print(f"Seeded: {db.query(Employee).count()} employees")
    print(f"Seeded: {db.query(Policy).count()} policies")
    print(f"Seeded: {db.query(LeaveBalance).count()} leave balance records")
    print(f"Seeded: {db.query(PayrollRecord).count()} payroll records")
    print(f"Seeded: {db.query(Project).count()} projects")
    print(f"Seeded: {db.query(Milestone).count()} milestones")
    print(f"Seeded: {db.query(Task).count()} tasks")
    print(f"Seeded: {db.query(Subtask).count()} subtasks")
    print(f"Seeded: {db.query(Ticket).count()} tickets")
    print(f"Tables: {', '.join(sorted(t for t in engine.dialect.get_table_names(engine.connect())))}")
    db.close()
    print("Database seeded successfully.")


if __name__ == "__main__":
    seed()
