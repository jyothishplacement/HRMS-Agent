"""Agent 9 — Project Management: manages tasks, milestones, project linkage."""
from datetime import datetime, timezone
from src.database import AuditLog
from src.DatabaseModels import Ticket, Project, Milestone, Task, ticket_project

AGENT_NAME = "ProjectManagementAgent"


def run(case_id: str, run_id: str, db):
    # Retrieves all projects linked to the ticket with their milestones, tasks, and progress
    ticket = db.query(Ticket).filter(Ticket.case_id == case_id).first()
    if not ticket:
        return {"agent": AGENT_NAME, "case_id": case_id, "status": "failed",
                "result": {}, "error": "Ticket not found"}

    linked_projects = ticket.projects
    if not linked_projects:
        _log(db, case_id, run_id, "project_check", "No linked projects")
        return {
            "agent": AGENT_NAME,
            "case_id": case_id,
            "status": "completed",
            "result": {"linked_projects": [], "has_projects": False},
            "error": None,
        }

    project_summaries = []
    for proj in linked_projects:
        milestones = db.query(Milestone).filter(
            Milestone.project_id == proj.id).all()
        tasks = db.query(Task).filter(Task.project_id == proj.id).all()

        milestone_data = [{"id": m.id, "name": m.name, "status": m.status,
                           "due_date": str(m.due_date) if m.due_date else None}
                          for m in milestones]

        task_data = [{"id": t.id, "name": t.name, "status": t.status,
                      "priority": t.priority, "owner": t.owner}
                     for t in tasks]

        total_milestones = len(milestones)
        done_milestones = sum(1 for m in milestones if m.status == "completed")

        project_summaries.append({
            "project_id": proj.id,
            "name": proj.name,
            "owner": proj.owner,
            "status": proj.status,
            "milestones": milestone_data,
            "tasks": task_data,
            "milestone_progress": f"{done_milestones}/{total_milestones}",
        })

    _log(db, case_id, run_id, "project_lookup",
         f"Found {len(project_summaries)} linked projects")

    return {
        "agent": AGENT_NAME,
        "case_id": case_id,
        "status": "completed",
        "result": {
            "linked_projects": project_summaries,
            "has_projects": True,
        },
        "error": None,
    }


def _log(db, case_id, run_id, action, details):
    # Writes an audit log entry for the Project Management Agent
    db.add(AuditLog(case_id=case_id, run_id=run_id, step=AGENT_NAME,
                     actor="agent", action=action, details=details,
                     timestamp=datetime.now(timezone.utc)))
    db.commit()
