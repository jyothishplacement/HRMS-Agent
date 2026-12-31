# HireDesk Workflow Documentation

## Overview
This document describes the complete workflow of the HireDesk AI agent system: a chatbot-first interface backed by a 9-agent LangGraph pipeline using real Gemini LLM calls (gemini-3.5-flash-lite).

## 1. Data Generation

### 1.1 Design Rationale
The `data/` folder is intentionally empty:
- **All data is invented** per capstone brief requirements
- **Runtime generation**: Data created by `seed_db.py` (10 employees, 6 policies, leave balances, payroll)
- **Ticket creation**: New tickets created via chatbot or React UI, processed by the agent pipeline

### 1.2 Seed Data (from seed_db.py)
- 10 employees across US, UK, India (5 roles: employee, manager, hr_officer, payroll_officer, admin)
- 6 HR policies (leave, salary, remote work — country-specific)
- Leave balances (annual + sick for 5 employees)
- 5 payroll records in USD, GBP, INR

## 2. User Flows

### 2.1 Primary Flow: Chatbot (Employee)

```mermaid
flowchart TD
    A[Employee opens Chat] --> B[Types message]
    B --> C[Gemini LLM classifies intent]
    C -->|create_ticket| D[Create ticket in DB]
    C -->|leave_balance| E[Lookup own leave data]
    C -->|policy_question| F[Search policies → Gemini synthesizes answer]
    C -->|payroll_info| G[Lookup own salary]
    C -->|check_status| H[Show ticket detail + agent response]
    C -->|escalate_human| I[Create high-priority ticket for HR]
    D --> J[Run 9-agent LangGraph workflow]
    J --> K{Needs approval?}
    K -->|Yes: salary/leaving| L[Status = pending, notify employee]
    K -->|No| M[Status = closed, show agent response]
```

### 2.2 Approval Flow: Chatbot (HR Officer)

```mermaid
flowchart TD
    A[HR Officer opens Chat] --> B[show pending tickets]
    B --> C[Lists all pending tickets]
    C --> D[approve HRT-... reason]
    D --> E{Self-approval check}
    E -->|Own ticket| F[BLOCKED: AR1 self-approval]
    E -->|Other's ticket| G[Status = approved]
    G --> H[Approval recorded in Approval table]
    H --> I[Employee notified]
    
    C --> J[reject HRT-... reason]
    J --> K[Status = closed, reason recorded]
    
    C --> L[send back HRT-... reason]
    L --> M[Status = open, employee asked for more info]
```

### 2.3 Challenge Flow: Employee

```mermaid
flowchart TD
    A[Employee sees closed ticket] --> B[challenge HRT-... reason]
    B --> C{Ticket owner check}
    C -->|Own ticket| D[Challenge registered]
    D --> E[Reviewer assigned from BACKUP_APPROVERS]
    E --> F[Status = pending, ticket assigned to reviewer]
    F --> G[Reviewer logs in, sees pending ticket]
    G --> H[Approve/Reject/Send back]
```

### 2.4 Agent Pipeline (LangGraph 9-Node Workflow)

```mermaid
flowchart TD
    A[run_ticket_workflow] --> B[1. Intake: sanitize, dedup, case ID]
    B --> C[2. Triage Agent LLM: category, priority, multi-area]
    C --> D[3. Employee Info Agent: record completeness]
    D --> E[4. Route: Orchestrator decides which subagents]
    E --> F[5. Execute Subagents with PreToolUse/PostToolUse hooks]
    F --> F1[Policy Knowledge LLM]
    F --> F2[HR Resolution LLM]
    F --> F3[Payroll Support]
    F --> F4[Project Management]
    F1 & F2 & F3 & F4 --> G[6. Quality Validation LLM]
    G --> H[7. Synthesize LLM: combine results into response]
    H --> I{8. Needs human approval?}
    I -->|Yes: salary/leaving/workplace| J[Approve node: status=pending]
    I -->|No| K[9. Close: save response, notify]
    J --> K
```

## 3. Technical Flows

### 3.1 API Call Flow

```
Chatbot/React UI → POST /mcp/bot/chat or /mcp/tools/case_create
    → FastAPI validates token (X-MCP-Token header)
    → Check RBAC permissions
    → LangGraph workflow: 9 nodes execute in order
    → Each node logs to audit_log table
    → Response saved to ticket.response column
    → Return to chatbot/UI
```

### 3.2 PreToolUse / PostToolUse Hooks

Every subagent execution goes through hooks (CS13/CS14):

**PreToolUse** (before agent runs):
- Role-based permission check (ROLE_TOOL_ACCESS)
- Cross-employee data block (payroll)
- Self-approval block (AR1)
- Approval gate for pay/employment changes
- Input validation and injection pattern detection

**PostToolUse** (after agent runs):
- Completeness check (agent, case_id, status required)
- Cross-employee data leak detection
- Anomaly detection (result size)
- PII sanitization for audit logs

## 4. Data Persistence

### 4.1 Database Schema (17 tables)

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `tickets` | HR ticket records | case_id, employee_id, category, priority, status, response, history |
| `employees` | Employee records | id, name, department, manager_id, country, role |
| `policies` | HR policy documents | id, title, body, category, country, version |
| `leave_balances` | Leave entitlements | employee_id, leave_type, balance, used, entitlement |
| `payroll` | Salary records | employee_id, salary, currency, payment_date |
| `approvals` | Human approval records | case_id, action, approver, reason, affects_pay, affects_employment |
| `audit_log` | Complete audit trail | case_id, run_id, step, actor, action, details, timestamp |
| `case_state` | Workflow state | case_id, current_step, tokens_used, cost_estimate |
| `case_history` | State snapshots | case_id, step_number, state_snapshot |
| `projects` | Project management | id, name, owner, status |
| `milestones` | Project milestones | id, project_id, name, due_date, status |
| `tasks` | Project tasks | id, project_id, name, priority, status |
| `subtasks` | Task subtasks | id, milestone_id, name, status |
| `provider_config` | LLM configuration | provider, model_name, cost_per_token |
| `ticket_task` | Many-to-many | ticket_id, task_id |
| `ticket_project` | Many-to-many | ticket_id, project_id |
| `task_subtask` | Many-to-many | task_id, subtask_id |

### 4.2 Important Logs

| Log Category | Fields | Requirement |
|-------------|--------|-------------|
| Run Trace | run_id, case_id, start/end time | OB1 |
| Agent History | agent, task, result, status, tokens | OB1, CS2 |
| Tool Calls | tool, input, output, latency | OB1, SP1 |
| Approval Log | case_id, action, approver, reason, affects_pay | AG3, SP4 |
| Token/Cost Log | tokens_used, cost_estimate, model | MT1-MT5, OB2 |
| Access Log | actor, target_id, granted/denied | SP3, AP7 |
| Hook Log | PreToolUse/PostToolUse, allowed/blocked | CS13, CS14 |

### 4.3 Data Masking (SP5, OB4)

PII fields (salary, bank_account, ssn, phone, email, address) are masked in audit logs via `_sanitize_for_log()` in hooks.py. Employee names are masked in multi-user views.

### 4.4 Resume Capability (AG8)

SQLite checkpointer saves state at each workflow step. On restart, the workflow resumes from the last checkpoint without losing approvals or repeating completed steps.
