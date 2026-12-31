from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Table, Text, JSON, Float, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base

# Association table for ticket-task many-to-many
ticket_task = Table(
    "ticket_task",
    Base.metadata,
    Column("ticket_id", Integer, ForeignKey("tickets.id"), primary_key=True),
    Column("task_id", Integer, ForeignKey("tasks.id"), primary_key=True),
)

# Association table for ticket-project many-to-many
ticket_project = Table(
    "ticket_project",
    Base.metadata,
    Column("ticket_id", Integer, ForeignKey("tickets.id"), primary_key=True),
    Column("project_id", Integer, ForeignKey("projects.id"), primary_key=True),
)

# Association table for task-subtask many-to-many
task_subtask = Table(
    "task_subtask",
    Base.metadata,
    Column("task_id", Integer, ForeignKey("tasks.id"), primary_key=True),
    Column("subtask_id", Integer, ForeignKey("subtasks.id"), primary_key=True),
)


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String, unique=True, nullable=False, index=True)
    employee_id = Column(String, ForeignKey("employees.id"), nullable=False, index=True)
    category = Column(String, nullable=False)
    priority = Column(String, nullable=False, default="medium")
    owner = Column(String, nullable=True, index=True)  # HR user ID
    status = Column(String, nullable=False, default="open")  # open, pending, approved, closed, reopened
    due_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    closed_at = Column(DateTime, nullable=True)
    subject = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    channel = Column(String, nullable=False)  # chat, web, email
    attachments = Column(JSON, nullable=True, default=list)
    history = Column(JSON, nullable=True, default=list)
    response = Column(Text, nullable=True)  # AI agent final response from workflow
    project_linked = Column(Boolean, nullable=False, default=False)
    multi_area = Column(Boolean, nullable=False, default=False)  # covers more than one HR area

    # Relationships
    employee = relationship("Employee", back_populates="tickets")
    tasks = relationship("Task", secondary=ticket_task, back_populates="tickets")
    projects = relationship("Project", secondary=ticket_project, back_populates="tickets")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    department = Column(String, nullable=True)
    manager_id = Column(String, nullable=True, index=True)
    country = Column(String, nullable=False)
    role = Column(String, nullable=False)  # employee, manager, hr_officer, payroll_officer, admin
    password_hash = Column(String, nullable=False, default="")
    joining_date = Column(DateTime, nullable=True)
    leaving_date = Column(DateTime, nullable=True)

    # Relationships
    tickets = relationship("Ticket", back_populates="employee")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    owner = Column(String, nullable=False, index=True)  # HR user ID
    description = Column(Text, nullable=True)
    country = Column(String, nullable=True)
    status = Column(String, nullable=False, default="active")  # active, on_hold, completed
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    milestones = relationship("Milestone", back_populates="project")
    tasks = relationship("Task", back_populates="project")
    tickets = relationship("Ticket", secondary=ticket_project, back_populates="projects")


class Milestone(Base):
    __tablename__ = "milestones"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    due_date = Column(DateTime, nullable=True)
    deliverables = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="pending")  # pending, in_progress, completed
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    project = relationship("Project", back_populates="milestones")
    subtasks = relationship("Subtask", back_populates="milestone")


class Subtask(Base):
    __tablename__ = "subtasks"

    id = Column(Integer, primary_key=True, index=True)
    milestone_id = Column(Integer, ForeignKey("milestones.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    owner = Column(String, nullable=True, index=True)
    status = Column(String, nullable=False, default="pending")  # pending, in_progress, completed, blocked
    due_date = Column(DateTime, nullable=True)
    blocked_reason = Column(String, nullable=True)
    blocked_by = Column(String, nullable=True)  # task ID or external dependency

    # Relationships
    milestone = relationship("Milestone", back_populates="subtasks")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    owner = Column(String, nullable=True, index=True)  # HR user or employee ID
    priority = Column(String, nullable=False, default="medium")
    status = Column(String, nullable=False, default="pending")  # pending, in_progress, blocked, completed, overdue
    start_date = Column(DateTime, nullable=True)
    due_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="tasks")
    subtasks = relationship("Subtask", secondary=task_subtask, backref="tasks")
    tickets = relationship("Ticket", secondary=ticket_task, back_populates="tasks")


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String, ForeignKey("tickets.case_id"), nullable=False, index=True)
    action = Column(String, nullable=False)  # approve, reject, send_back
    approver = Column(String, nullable=False)  # user ID
    approved_at = Column(DateTime, default=datetime.utcnow)
    reason = Column(String, nullable=True)
    affects_pay = Column(Boolean, nullable=False, default=False)
    affects_employment = Column(Boolean, nullable=False, default=False)
    status = Column(String, nullable=False, default="pending")  # pending, approved, rejected


class Policy(Base):
    __tablename__ = "policies"

    id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    category = Column(String, nullable=False, index=True)
    country = Column(String, nullable=False, default="all")
    version = Column(String, nullable=False)
    effective_date = Column(String, nullable=True)
    expiry_date = Column(String, nullable=True)


class LeaveBalance(Base):
    __tablename__ = "leave_balances"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(String, ForeignKey("employees.id"), nullable=False, index=True)
    leave_type = Column(String, nullable=False)  # annual, sick
    balance = Column(Integer, nullable=False)
    used = Column(Integer, nullable=False, default=0)
    entitlement = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)


class PayrollRecord(Base):
    __tablename__ = "payroll"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(String, ForeignKey("employees.id"), nullable=False, unique=True, index=True)
    salary = Column(String, nullable=False)
    currency = Column(String, nullable=False)
    payment_date = Column(String, nullable=True)


