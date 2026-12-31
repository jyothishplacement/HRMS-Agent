# HireDesk Design Decisions

All design decisions with justifications against requirement IDs.

## Architecture Choice: Chatbot-First with 9-Agent LangGraph Pipeline (AP3)

### Decision
HireDesk uses a chatbot-first architecture where the AI chatbot (powered by Gemini LLM) is the primary interface. All user messages are classified into 18 intents by Gemini — no rule-based keyword matching. The chatbot triggers a deterministic 9-agent LangGraph workflow for ticket processing, with real Gemini LLM calls for 4 agents (triage, policy, resolution, validation) and rule-based logic for 5 agents.

### Justification vs Requirement IDs
- **AP3**: Compared fixed workflow, single model with tools, Skills and multiple agents; chose chatbot + coded workflow + 9 agents with selective LLM use
- **AG1-AG9**: 9-agent architecture (1 orchestrator + 8 specialized) with clearly limited duties, specific tools, and stopping conditions
- **SP2**: Critical rules (pay/employment changes need human approval, least-privilege, no self-approval) enforced in code, not prompts
- **IT1**: Agents have clear instructions on scope, forbidden promises, and handover rules

### Alternative Considered & Rejected
- **Rule-based chatbot**: Keyword matching is brittle, misses natural language variation; Gemini handles any phrasing
- **Single LLM for everything**: Too expensive and slow; selective LLM use (4 of 9 agents) balances quality and cost
- **UI-only (no chatbot)**: Users prefer conversational interfaces for HR tasks; chatbot enables approve/reject via natural language

## Gemini Model Selection (MT1, CS8)

### Decision
Use gemini-3.5-flash-lite as the single model for all LLM work. It provides the best balance of capability, cost, and free-tier quota for the prototype.

### Justification
- **MT1**: Model justified per use case — flash-lite handles intent classification, triage, policy synthesis, resolution writing, and quality validation effectively
- **CS8**: Single model simplifies routing; model switching can be added later by updating `src/llm.py` MODELS dict
- **Cost**: gemini-3.5-flash-lite at $0.000075/1K input tokens is cost-effective for all tasks

### Alternative Considered & Rejected
- **gemini-3.5-flash**: Higher capability but only 20 req/day on free tier; flash-lite has much higher limits
- **Multi-model routing**: Added complexity without proportional benefit for this prototype; architecture supports it via MODELS dict
- **OpenAI/Anthropic**: Would require additional API keys; Gemini provides sufficient capability

## Human Approval System (AG3, SP2, AR1-AR3)

### Decision
Human approval via chatbot (approve/reject/send_back intents) and React UI (Approval Panel with buttons). Approval records stored in dedicated Approval table with reason, affects_pay, affects_employment flags.

### Justification vs Requirement IDs
- **AG3**: Person can approve, reject, or send back — all three actions supported via chat and UI
- **SP2**: Approval requirement coded in `hr_resolution.py` (APPROVAL_CATEGORIES) and `hooks.py` (APPROVAL_REQUIRED_CATEGORIES), not dependent on LLM compliance
- **AR1**: Self-approval blocked in `hooks.py:68-70` (PreToolUse) and `mcp/server.py` (case_update endpoint) — employee_id != approver_id enforced in code
- **AR2**: Backup approver escalation after 4 hours via `governance.py:check_stale_approvals()`
- **AR3**: Challenge mechanism via `governance.py:challenge_outcome()` — assigns reviewer from BACKUP_APPROVERS dict

### Approval Categories
| Category | Requires Approval | Backup Approver |
|----------|------------------|-----------------|
| salary | Always | E003 (Carol Davis, HR Officer) |
| leaving | Always | E003 |
| workplace_concern | Always | M002 (Grace Chen, Manager) |
| leave (beyond entitlement) | When balance = 0 | E003 |

## MCP Tool Access Control (SP3, CS13-CS14)

### Decision
FastAPI MCP server with token-based authentication. PreToolUse hook checks role-based permissions before every agent runs. PostToolUse hook sanitizes PII from audit logs.

### Role → Permitted Agents
| Role | Can access |
|------|-----------|
| employee | policy_knowledge, employee_info |
| manager | + hr_resolution, project_management |
| hr_officer | + payroll_support |
| payroll_officer | + payroll_support |
| admin | all agents |

### Justification
- **SP3**: Least-privilege enforced — employee can only access own data
- **CS13**: PreToolUse checks permission, inputs, approval before every agent runs
- **CS14**: PostToolUse checks completeness, sanitizes PII, detects anomalies — cannot undo already-executed actions

## 5-Screen React UI (DR1)

### Decision
Simplified from 11 tabs to 5 screens with role-aware navigation. Chat is the default landing page.

### Screen Access by Role
| Screen | Employee | Manager | HR Officer | Admin |
|--------|----------|---------|------------|-------|
| Dashboard | Yes | Yes | Yes | Yes |
| Tickets | Yes | Yes | Yes | Yes |
| Chat | Yes | Yes | Yes | Yes |
| Agents | — | Yes | Yes | Yes |
| Telemetry | — | — | Yes | Yes |

### Justification
- **DR1**: 5 roles with distinct access levels
- **DR2**: Dashboard shows open, overdue, urgent, reopened, approval-waiting counts
- Focus on agent development (the capstone's core value) rather than UI complexity

## Decision Matrix (AP1)

| Action | Agent | Person | Both | Reason |
|--------|-------|--------|------|--------|
| Create ticket | Chatbot/Orchestrator | | | Low harm, reversible |
| Classify ticket | Triage (LLM) | | | Low harm, correctable |
| Policy answer | Policy Knowledge (LLM) | | | Low harm, cites sources |
| Salary lookup (own) | Payroll Support | | | Low harm, SP3 enforced |
| Salary lookup (other) | | BLOCKED | | Violates SP3 |
| Pay change approval | | Person | | High harm, irreversible |
| Leave approval (within entitlement) | HR Resolution | | | Low harm, balance checked |
| Leave approval (beyond entitlement) | | Person | | Moderate harm |
| Quality validation | Quality Validation (LLM) | | | Pre-closure check |
| Approve/reject ticket | | Person | | High harm, accountability |
| Challenge outcome | | Person | | AR3 human review |
| Agent takeover | | Person (authorized) | | AG10 manual override |
