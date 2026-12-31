# HireDesk Build Plan

## Goal
Build an AI agent helpdesk for HR tickets and show that it is useful, safe and ready to grow. All data is invented. The system uses real Gemini LLM calls for intent classification, ticket triage, policy synthesis, resolution writing, and quality validation.

## Stack
| Part | Choice |
|---|---|
| Language | Python 3.12 |
| Workflow and agents | LangGraph with SQLite checkpointer |
| Models | Google Gemini (gemini-3.5-flash-lite) — real API calls for 4 agents + chatbot |
| Database and case state | SQLite (development) or PostgreSQL (production) with SQLAlchemy 2.0 |
| Frontend | React UI (5 screens: Dashboard, Tickets, Chat, Agents, Telemetry) |
| Primary interface | AI Chatbot with 18 LLM-classified intents |
| Tools | MCP server with token-based least-privilege auth |
| Coding assistant | Claude Code |

## Architecture
```
User (any role)
    |
AI Chatbot (18 intents, Gemini LLM classification)
    |
FastAPI MCP Server (36 endpoints)
    |
LangGraph Workflow (9 nodes)
    |
Ticket Orchestrator → dispatches to subagents:
    ├── Ticket Triage (LLM)
    ├── Policy Knowledge (LLM)
    ├── Employee Info
    ├── HR Resolution (LLM)
    ├── Payroll Support
    ├── Project Management
    └── Analytics
    |
Quality Validation (LLM)
    |
Synthesize (LLM) → Approve? → Close
```

## Rules that never change
- Pay and employment changes need human approval. Code-enforced (SP2, LangGraph interrupt).
- Critical rules live in code, not prompts (SP2).
- An agent never has more access than the person it acts for (SP3).
- No secrets or personal data in code or logs (SP3).
- Employees can always reach a person (AR3).
- Self-approval blocked: nobody approves their own ticket (AR1).
- Core requirements come before Advanced ones.
- Every feature has tests (TR1 — 75 test cases).

## Models & Providers
| Provider | Model | Use Case | Status |
|---|---|---|---|
| Google Gemini | gemini-3.5-flash-lite | All LLM work: intent classification, triage, policy, resolution, synthesis, validation | **Active — real API calls** |

All LLM calls go through `src/llm.py` which handles token tracking, cost estimation, and audit logging.

## 9-Agent Architecture
| # | Agent | LLM | Purpose |
|---|-------|-----|---------|
| 1 | Ticket Orchestrator | No | Routes tickets to subagents by category |
| 2 | Ticket Triage | Gemini | Classifies category, priority, multi-area |
| 3 | Policy Knowledge | Gemini | Retrieves and synthesizes policy answers with citations |
| 4 | Employee Info | No | Checks employee record completeness |
| 5 | HR Resolution | Gemini | Handles leave, flags approvals, generates responses |
| 6 | Payroll Support | No | Salary lookup with own-data-only access control |
| 7 | Quality Validation | Gemini | Validates all outputs before closure |
| 8 | Project Management | No | Reports linked projects with milestones/tasks |
| 9 | Analytics | No | Aggregates ticket stats by status/category/priority |

## Chatbot (18 Intents)
All intent classification is done by Gemini LLM — no rule-based keyword matching.

Employee intents: greeting, create_ticket, check_status, list_tickets, challenge_ticket, reopen_ticket, escalate_ticket, policy_question, leave_balance, payroll_info, escalate_human, agent_activity, general_question

HR/Admin additional intents: approve_ticket, reject_ticket, send_back_ticket, close_ticket, reassign_ticket

## Human Approval Flow
- Categories requiring approval: salary, leaving, workplace_concern
- Self-approval blocked (AR1): employee_id != approver_id enforced in code
- Backup approver escalation after 4 hours (AR2)
- Challenge mechanism (AR3): assigns reviewer from BACKUP_APPROVERS
- Approval records stored in Approval table with reason, affects_pay, affects_employment

## React UI — 5 Screens
| Role | Sees |
|------|------|
| Employee | Dashboard, Tickets, Chat |
| Manager | Dashboard, Tickets, Chat, Agents |
| HR Officer / Admin | Dashboard, Tickets, Chat, Agents, Telemetry |

Chat is the default landing page.

## Steps Completed

### 1-4. Foundation ✅
- CLAUDE.md, design decisions, subagent definitions, seed data, 75 test cases

### 5. Case Store and Workflow ✅
- SQLite schema (17 tables), LangGraph 9-node pipeline, SQLite checkpointer

### 6. MCP Server and Hooks ✅
- FastAPI MCP server with 36 endpoints, PreToolUse/PostToolUse hooks, RBAC enforcement

### 7. Approvals and Takeover ✅
- Approve/reject/send_back via chatbot and UI, self-approval block (AR1), backup escalation (AR2), challenge mechanism (AR3)

### 8. Screens ✅
- React UI with 5 role-aware screens, chatbot as primary interface

### 9. Orchestration ✅
- 9-agent pipeline: 1 orchestrator + 8 subagents, structured messages, scratchpads, quality validation before closure

### 10-11. Model Routing and Cost ✅
- gemini-3.5-flash-lite for all LLM work, token tracking and cost estimation per call, budget enforcement

### 12-16. Tracing, Security, Evaluation, Submission ✅
- Full audit trail, 15 attack vector tests, Gemini-powered chatbot with 18 intents, role-aware UI

## Verification Status

- 9-agent architecture: 1 orchestrator + 8 subagents, 4 use Gemini LLM
- Chatbot: 18 intents, all LLM-classified by Gemini (no rule-based fallback)
- Real Gemini API calls via gemini-3.5-flash-lite
- SQLite with 17 tables and SQLite checkpointer for crash recovery
- 36 API endpoints including approve/reject/send_back/challenge
- 5-screen React UI with role-aware navigation
- Full audit trail with token/cost tracking per LLM call
- RBAC: 5 roles (employee, manager, hr_officer, payroll_officer, admin)
- Security: SP1-SP4 enforced in code, 15 attack vectors tested

## Done by people

- [ ] Get at least five test users to rate it (target 4 out of 5)
- [ ] Review and own the code
- [ ] Rehearse the demo
- [ ] Set GEMINI_API_KEY environment variable
- [ ] Run `python seed_db.py` to create database
- [ ] Run `start.bat` to launch both servers
