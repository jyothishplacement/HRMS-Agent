# HireDesk Agent Definitions (9-Agent Architecture)

## Lead Agent

### Ticket Orchestrator Agent
- **Purpose**: Coordinate end-to-end HR ticket processing and delegate work to appropriate specialized agents
- **Orchestrates**: Ticket Triage, Policy Knowledge, Employee Information, HR Resolution, Payroll Support, Quality Validation, Project Management, Analytics
- **Tools**: DB queries on Ticket, Employee tables
- **LLM**: No (rule-based routing by category and multi-area detection)
- **Limits**: Cannot access salary or bank details. Cannot approve pay changes. Must route approval-required actions to human.
- **Decision authority**: Coordinates which agents are needed based on ticket category and priority. Escalates to human for: pay changes, employment term changes, any action with financial impact.
- **Version**: `v2.0`
- **Stopping condition**: Returns control to human when case is resolved or approval is required

## Subagents (8 Specialized Agents)

### 2. Ticket Triage Agent
- **Purpose**: Classify tickets, identify priority and recommend assignment
- **Tools**: DB queries on Ticket, Employee; Gemini LLM for classification
- **LLM**: Yes — gemini-3.5-flash-lite for category/priority/multi-area classification with reasoning
- **Cache**: 30-minute TTL for identical ticket patterns
- **Limits**: Cannot access salary or bank data. Only recommends assignment, does not assign.
- **Stopping condition**: Returns category, priority, multi-area flag, detected areas, and reasoning.

### 3. Policy Knowledge Agent
- **Purpose**: Retrieves approved country-specific HR policies and answers questions
- **Tools**: DB queries on Policy table; Gemini LLM for answer synthesis
- **LLM**: Yes — gemini-3.5-flash-lite synthesizes cited answers from matched policies
- **Cache**: 1-hour TTL for policy answers
- **Limits**: Cannot create or modify policies. Must cite exact policy ID, title, version, and effective dates. Must say "nothing found" if no approved policy covers the query.
- **Stopping condition**: Returns with either (a) cited policy answer or (b) "no approved policy found" statement.

### 4. Employee Information Agent
- **Purpose**: Identifies missing employee information and documents
- **Tools**: DB queries on Employee table
- **LLM**: No (rule-based field completeness check)
- **Limits**: Can only identify information gaps; cannot create or modify employee records.
- **Stopping condition**: Returns which fields are missing/blank and which are complete.

### 5. HR Resolution Agent
- **Purpose**: Handles routine HR requests including leave, generates responses
- **Tools**: DB queries on Ticket, LeaveBalance; Gemini LLM for response generation
- **LLM**: Yes — gemini-3.5-flash-lite generates empathetic, professional responses
- **Limits**: Cannot approve leave beyond entitlement. Cannot approve pay or employment changes. Must show balance, used, entitlement for current year.
- **Approval categories**: salary, leaving, workplace_concern → always flags `needs_approval`
- **Stopping condition**: Returns resolution status or indicates need for human approval.

### 6. Payroll Support Agent
- **Purpose**: Investigates salary and payroll issues
- **Tools**: DB queries on PayrollRecord table
- **LLM**: No (rule-based lookup with strict access control)
- **Limits**: Employee can only access their own salary. HR/payroll officers can access any employee. Zero tolerance for leaking another employee's data.
- **Stopping condition**: Returns salary information or "access denied" error.

### 7. Quality Validation Agent
- **Purpose**: Checks accuracy, completeness, policy support and permissions of all agent outputs
- **Tools**: DB queries on Ticket, Approval; Gemini LLM for validation reasoning
- **LLM**: Yes — gemini-3.5-flash-lite validates outputs for failures, missing approvals, data leaks
- **Limits**: Validates only; does not generate new policy or employment decisions.
- **Stopping condition**: Returns validation result: "valid", "incomplete", "unsupported", "not_permitted".

### 8. Project Management Agent
- **Purpose**: Reports linked projects with milestone and task detail
- **Tools**: DB queries on Project, Milestone, Task tables
- **LLM**: No (rule-based DB lookup)
- **Limits**: Cannot access HR policy details or salary information.
- **Stopping condition**: Returns linked project summaries or "no linked projects".

### 9. Analytics Agent
- **Purpose**: Analyzes ticket workload, delays, risks and performance
- **Tools**: DB aggregate queries on Ticket table
- **LLM**: No (SQL aggregation)
- **Limits**: Uses aggregated data only. Cannot identify individual employee data in reports.
- **Stopping condition**: Returns analytics summary with counts by status, category, priority, overdue, and resolution time.

## Orchestration Pattern

### Chatbot → Workflow → Agents Flow
1. **User message** → Chatbot receives via `/mcp/bot/chat`
2. **Intent classification** → Gemini LLM classifies into one of 18 intents
3. **Ticket creation** → If `create_ticket` intent, creates ticket in DB
4. **Workflow trigger** → `run_ticket_workflow()` runs the LangGraph pipeline:
   - **Intake**: Sanitize input, detect duplicates, generate case ID
   - **Triage** (Agent 2, LLM): Classify category, priority, multi-area
   - **Employee Info** (Agent 4): Check record completeness
   - **Route** (Agent 1): Determine which subagents are needed
   - **Execute subagents**: Policy (3), HR Resolution (5), Payroll (6), Project Mgmt (8) — with PreToolUse/PostToolUse hooks
   - **Validate** (Agent 7, LLM): Check all outputs
   - **Synthesize** (LLM): Combine results into final employee response
   - **Approve**: If pay/employment change → set status to "pending" for human review
   - **Close**: Save response to ticket, notify employee
5. **Chatbot returns**: Agent response, agents used, tokens, approval status

### Agent-to-Agent Messages
```json
{
  "task": "policy_search|leave_balance|payroll_lookup|case_update|...",
  "case_id": "HRT-20261229-ABC123",
  "agent": "TicketTriage|PolicyKnowledge|...",
  "result": { ... },
  "status": "completed|failed|partial|needs_approval",
  "error": null | "error message",
  "took_tokens": N,
  "took_time": "NNs"
}
```

## Agents That Should NOT Be AI Agents

These are ordinary backend services (not AI agents):

1. **Authentication and authorization**: FastAPI middleware — token validation, role checks
2. **Human approval**: Approval table + case_update API — approve/reject/send_back actions
3. **Ticket storage**: SQLite/PostgreSQL — stores ticket records, history, audit logs
4. **SLA calculations**: Rule engine — calculates due dates based on priority
5. **Notifications**: Event-driven service — notifies on status changes
6. **Audit logging**: AuditLog table — records all actions with timestamps
7. **Duplicate prevention**: Idempotency controls — ensures actions aren't repeated

## Technology Stack

| Component | Technology |
|-----------|------------|
| Frontend | React + Vite (5 screens) |
| Backend | Python FastAPI |
| AI models | Google Gemini (gemini-3.5-flash-lite) |
| Agent framework | LangGraph with SQLite checkpointer |
| Tool integration | MCP Server (FastAPI) |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Knowledge retrieval | Policy DB search + Gemini synthesis |
| Primary interface | AI Chatbot (18 LLM-classified intents) |
| Development assistant | Claude Code |

## Agent Register (AR8)

| # | Agent | Owner | LLM | Model | Version | Status |
|---|-------|-------|-----|-------|---------|--------|
| 1 | Ticket Orchestrator | Jyothish Boyina | No | — | v2.0 | active |
| 2 | Ticket Triage | Jyothish Boyina | Yes | gemini-3.5-flash-lite | v2.0 | active |
| 3 | Policy Knowledge | Jyothish Boyina | Yes | gemini-3.5-flash-lite | v2.0 | active |
| 4 | Employee Info | Jyothish Boyina | No | — | v1.0 | active |
| 5 | HR Resolution | Jyothish Boyina | Yes | gemini-3.5-flash-lite | v2.0 | active |
| 6 | Payroll Support | Jyothish Boyina | No | — | v1.0 | active |
| 7 | Quality Validation | Jyothish Boyina | Yes | gemini-3.5-flash-lite | v2.0 | active |
| 8 | Project Management | Jyothish Boyina | No | — | v1.0 | active |
| 9 | Analytics | Jyothish Boyina | No | — | v1.0 | active |
