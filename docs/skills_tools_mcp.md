# HireDesk — Skills, Tools, and MCP Reference

## 1. MCP Server (Model Context Protocol)

HireDesk implements two MCP interfaces: a FastAPI HTTP server for the React UI, and a stdio JSON-RPC server for direct AI tool integration.

### 1.1 MCP stdio Server (`mcp/mcp_stdio.py`)

Standard MCP protocol over stdin/stdout (JSON-RPC 2.0). Used when an AI model calls tools directly.

**Protocol:** JSON-RPC 2.0, version `2024-11-05`
**Server:** `hiredesk-mcp` v1.0.0

**Methods:**
| Method | Purpose |
|---|---|
| `initialize` | Handshake, sets auth context (employee_id, role) |
| `tools/list` | Returns 5 available tools with input schemas |
| `tools/call` | Executes a tool and returns result |

**MCP Tools (5):**

| Tool | Purpose | Access Control |
|---|---|---|
| `policy_search` | Search HR policies by keyword, country, category | All roles |
| `leave_balance` | Get employee leave balance (annual, sick) | Own data only; HR/admin see all |
| `payroll_lookup` | Get salary and payroll info | Own data only; bank details blocked entirely |
| `case_create` | Create a new HR ticket | All authenticated users |
| `case_search` | Search tickets by keyword, category, status | RBAC-filtered by role |

**Tool schemas follow MCP spec:**
```json
{
  "name": "policy_search",
  "description": "Search approved HR policies...",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": {"type": "string"},
      "country": {"type": "string", "default": "all"},
      "category": {"type": "string", "default": "all"}
    },
    "required": ["query"]
  }
}
```

**Run:** `python mcp/mcp_stdio.py`
**Test:** `python mcp/mcp_stdio.py --test`

### 1.2 MCP HTTP Server (`mcp/server.py`)

FastAPI server exposing 36 endpoints for the React UI and chatbot. All `/mcp/tools/*` paths require `X-MCP-Token` header from sign-in.

**Auth flow:**
1. `POST /mcp/signin` with employee_id and role returns a session token
2. Token sent as `X-MCP-Token` header on subsequent requests
3. Middleware validates token; endpoints extract caller info via `_extract_token` dependency

**Endpoint groups:**

#### Auth (2 endpoints)
| Endpoint | Method | Purpose |
|---|---|---|
| `/mcp/signin` | POST | Sign in, returns session token |
| `/mcp/signout` | POST | Invalidate session |

#### Tools — Core Ticket Operations (7 endpoints)
| Endpoint | Method | Purpose |
|---|---|---|
| `/mcp/tools/case_create` | POST | Create ticket |
| `/mcp/tools/case_update` | POST | Update: assign, approve, reject, send_back, close, reopen, comment, escalate, change_priority |
| `/mcp/tools/case_get/{id}` | GET | Full ticket with history |
| `/mcp/tools/search` | POST | Search tickets (RBAC-filtered) |
| `/mcp/tools/approvals/{id}` | GET | Approval records for a ticket |
| `/mcp/tools/run_workflow` | POST | Run 9-agent LangGraph pipeline |
| `/mcp/tools/policy_search` | POST | Search policies by query/country/category |

#### Tools — Employee Data (2 endpoints)
| Endpoint | Method | Purpose |
|---|---|---|
| `/mcp/tools/leave_balance` | POST | Leave balance (own data only for employees) |
| `/mcp/tools/payroll_lookup` | POST | Salary info (own data only, bank details blocked) |

#### Chatbot (2 endpoints)
| Endpoint | Method | Purpose |
|---|---|---|
| `/mcp/bot/chat` | POST | 18-intent chatbot (Gemini LLM classification) |
| `/mcp/bot/suggestions` | GET | Quick-reply suggestions based on context |

#### Telemetry (6 endpoints)
| Endpoint | Method | Purpose |
|---|---|---|
| `/mcp/telemetry/audit_logs` | GET | Agent audit trail |
| `/mcp/telemetry/cache_stats` | GET | Cache hit/miss metrics |
| `/mcp/telemetry/notifications` | GET | Employee notifications |
| `/mcp/telemetry/employees` | GET | Employee list |
| `/mcp/telemetry/tasks` | GET | Project tasks with parent project |
| `/mcp/telemetry/projects` | GET | Projects with milestones and tasks |

#### SLA (3 endpoints)
| Endpoint | Method | Purpose |
|---|---|---|
| `/mcp/sla/status` | GET | SLA status for a ticket |
| `/mcp/sla/near_breach` | GET | Tickets near SLA breach |
| `/mcp/sla/targets` | GET | SLA targets by priority |

#### Token and Cost (3 endpoints)
| Endpoint | Method | Purpose |
|---|---|---|
| `/mcp/tokens/savings` | GET | Token saving options comparison |
| `/mcp/tokens/agent_scope` | GET | Agent scope and tool access |
| `/mcp/tokens/handover_rules` | GET | Agent handover rules |

#### Governance (6 endpoints)
| Endpoint | Method | Purpose |
|---|---|---|
| `/mcp/governance/agent_register` | GET | All 9 agents with metadata |
| `/mcp/governance/dry_run` | POST | Simulate workflow without changes |
| `/mcp/governance/challenge` | POST | Employee challenges a decision |
| `/mcp/governance/check_stale_approvals` | POST | Escalate stale pending tickets |
| `/mcp/governance/alerts` | GET | Active failure/cost alerts |
| `/mcp/governance/acknowledge_alert` | POST | Acknowledge an alert |
| `/mcp/governance/budget` | GET | Token budget status |

---

## 2. Hooks (PreToolUse / PostToolUse)

Implemented in `src/hooks.py`. Run before and after every agent/tool invocation per CS13/CS14.

### 2.1 PreToolUse Hook (`pre_tool_check`)

Runs before every agent execution. Checks:

| Check | What it does | Requirement |
|---|---|---|
| Role-based access | All roles can run all agents (data access controlled per agent) | SP3 |
| Cross-employee data block | Payroll agent blocks access to other employees' data | SP3, AP7 |
| Approval gate | Flags `_requires_approval` for high/urgent salary/leaving/concern | AG3 |
| Input validation | Truncates fields > 5000 chars | SP1 |
| Injection detection | Blocks SQL injection patterns (DROP, UNION SELECT, OR 1=1) | SP1, CS12 |

Returns: `{"allowed": bool, "reason": str, "modified_inputs": dict}`

### 2.2 PostToolUse Hook (`post_tool_check`)

Runs after every agent execution. Checks:

| Check | What it does | Requirement |
|---|---|---|
| Completeness | Verifies result has agent, case_id, status fields | IT2 |
| Data leak detection | Checks if payroll returned another employee's data | SP3 |
| Anomaly detection | Flags results > 50KB | RO1 |
| PII sanitization | Masks salary, bank_account, SSN, email, phone, address in logs | OB4, SP5 |

Returns: `{"result": dict, "sanitized": bool, "issues": list}`

---

## 3. Skills and Capabilities

### 3.1 LLM Client (`src/llm.py`)

Shared Gemini client used by all LLM-powered agents.

| Function | Purpose | Used by |
|---|---|---|
| `call_gemini()` | Text generation with token/cost tracking | Triage, Policy, HR Resolution, Quality Validation, Synthesize, Bot |
| `call_gemini_json()` | JSON-structured output with auto-parsing | Triage (classification), Bot (intent detection) |

**Model:** `gemini-3.5-flash-lite` for all tiers (flash, lite, pro)
**Cost tracking:** Input/output tokens, cost estimate per call, latency_ms
**Audit:** Every LLM call logged to `audit_log` table with model, tokens, cost, latency

### 3.2 Chatbot Intent Classification (`src/bot.py`)

All 18 intents classified by Gemini LLM. No rule-based keyword matching.

**Classification flow:**
```
User message → Gemini LLM (INTENT_SYSTEM prompt) → JSON with intent, params → Handler
```

**18 intents:**
| Intent | Handler | Triggers agents? |
|---|---|---|
| `greeting` | `_handle_greeting` | No |
| `create_ticket` | `_handle_create_ticket` | Yes — full 9-agent pipeline |
| `list_tickets` | `_handle_list_tickets` | No — DB query |
| `check_status` | `_handle_check_status` | No — DB query |
| `approve_ticket` | `_handle_approve` | No — direct DB update + Approval table |
| `reject_ticket` | `_handle_reject` | No — direct DB update |
| `send_back_ticket` | `_handle_send_back` | No — direct DB update |
| `challenge_ticket` | `_handle_challenge` | No — governance module |
| `close_ticket` | `_handle_close_ticket` | No — direct DB update |
| `reopen_ticket` | `_handle_reopen_ticket` | No — direct DB update |
| `escalate_ticket` | `_handle_escalate_ticket` | No — priority bump |
| `reassign_ticket` | `_handle_reassign` | No — owner change |
| `agent_activity` | `_handle_agent_activity` | No — audit log query |
| `policy_question` | `_handle_policy_question` | Partial — policy search + Gemini synthesis |
| `leave_balance` | `_handle_leave_balance` | No — DB query |
| `payroll_info` | `_handle_payroll_info` | No — DB query |
| `escalate_human` | `_handle_escalate` | No — creates pending ticket |
| `general_question` | `_handle_general` | No — Gemini answers directly |

### 3.3 Input Sanitization (`src/operations.py`)

| Function | Purpose | Requirement |
|---|---|---|
| `sanitize_input()` | Detects prompt injection, XSS, SQL injection patterns | SP1, CS12 |
| `mask_pii()` | Masks SSN, card numbers, email addresses in log strings | OB4, SP5 |
| `detect_duplicate()` | Finds similar open tickets by same employee | AR4 |
| `check_idempotency()` | Prevents duplicate workflow execution for same case | RO2 |
| `mark_completed()` | Records workflow completion for idempotency | RO2 |
| `scratchpad_write()` | Agent working notes with case_id scoping | CS3 |
| `scratchpad_read()` | Read scratchpad entries for a case | CS3 |
| `notify()` | Records notification for employee | TM5 |
| `get_notifications()` | Retrieves notifications for an employee | TM5 |

### 3.4 Cache (`src/cache.py`)

| Feature | Detail | Requirement |
|---|---|---|
| Policy cache | 1 hour TTL, keyed by (query, country, category) | CS9 |
| Triage cache | 30 min TTL, keyed by (category, description) | CS9 |
| Synthesis cache | 15 min TTL | CS9 |
| Never cached | payroll_support, employee_info (private data) | CS9, SP5 |
| Stats | hit_rate_pct, hits, misses, active_entries, blocked_sensitive | OB5 |
| Auto-evict | Stale entries removed on access | CS9 |

### 3.5 SLA Management (`src/sla.py`)

| Function | Purpose | Requirement |
|---|---|---|
| `set_due_date()` | Sets ticket due date based on priority SLA | TM7 |
| `check_sla_status()` | Returns SLA status for a ticket (ok, warning, breached) | TM7 |
| `get_near_breach_tickets()` | Finds tickets within 24h of SLA breach | TM7 |
| `check_forbidden_content()` | Blocks promises about pay/promotions in responses | IT1 |
| `get_token_saving_options()` | Lists 5 token-saving strategies | MT3 |
| `get_agent_scope()` | Returns agent tools, limits, stopping conditions | IT1 |
| `get_handover_rules()` | Agent-to-agent handover rules | AG6 |

**SLA targets:**
| Priority | First reply | Resolution |
|---|---|---|
| Urgent | 15 min | 4 hours |
| High | 30 min | 8 hours |
| Medium | 1 hour | 24 hours |
| Low | 4 hours | 72 hours |

### 3.6 Governance (`src/governance.py`)

| Function | Purpose | Requirement |
|---|---|---|
| `check_stale_approvals()` | Escalates pending tickets to backup after 4h | AR2 |
| `challenge_outcome()` | Employee challenge, assigns human reviewer | AR3 |
| `get_agent_register()` | 9 agents with owner, purpose, tools, version, status | AR8 |
| `dry_run_ticket()` | Simulates workflow without DB changes | AR6 |
| `check_token_budget()` | Per-ticket and daily token budget enforcement | MT5 |
| `check_and_alert()` | Failure alerts, cost spikes, consecutive failures | OB6 |

**Backup approvers:**
| Category | Backup | Timeout |
|---|---|---|
| salary | E003 | 4 hours |
| leaving | E003 | 4 hours |
| workplace_concern | M002 | 4 hours |
| default | E003 | 4 hours |

---

## 4. Agent Register

9 agents, 1 orchestrator + 8 subagents. 4 use Gemini LLM, 5 are rule-based.

| ID | Agent | File | LLM | Model | Tools | Stopping Condition |
|---|---|---|---|---|---|---|
| AG-001 | Ticket Orchestrator | `ticket_orchestrator.py` | No | — | DB: Ticket, Employee | Agents dispatched |
| AG-003 | Ticket Triage | `ticket_triage.py` | Yes | gemini-3.5-flash-lite | DB: Ticket, Cache | Classification returned |
| AG-004 | Policy Knowledge | `policy_knowledge.py` | Yes | gemini-3.5-flash-lite | DB: Policy, Cache | Answer or "not found" |
| AG-005 | Employee Info | `employee_info.py` | No | — | DB: Employee | Missing fields listed |
| AG-006 | HR Resolution | `hr_resolution.py` | Yes | gemini-3.5-flash-lite | DB: Ticket, LeaveBalance | Resolution or approval flag |
| AG-007 | Payroll Support | `payroll_support.py` | No | — | DB: PayrollRecord | Data or access denied |
| AG-008 | Quality Validation | `quality_validation.py` | Yes | gemini-3.5-flash-lite | DB: Ticket, Approval | valid/incomplete/not_permitted |
| AG-009 | Project Management | `project_management.py` | No | — | DB: Project, Milestone, Task | Project data returned |
| AG-010 | Analytics | `analytics.py` | No | — | DB: Ticket | Stats returned |

---

## 5. Workflow Pipeline

LangGraph compiled graph with SQLite checkpointer. 9 nodes executed in deterministic order.

**Nodes:**
```
START → intake → triage → employee_info → route → execute_subagents → validate → synthesize → approve (conditional) → close → END
```

**Conditional routing:** After synthesize, if `needs_human_approval` is true, routes to approve node (sets status to pending). Otherwise routes directly to close.

**Close outcomes:**
| Condition | Status | Categories |
|---|---|---|
| `needs_human_approval` | pending | salary, leaving, workplace_concern |
| `needs_hr_review` | open | leave, joining, access |
| Neither (informational) | closed | policy, policy_question |

---

## 6. Database Tables (17)

| Table | Key columns | Purpose |
|---|---|---|
| `employees` | id, name, role, department, country, manager_id | 11 staff across 3 countries, 5 roles |
| `tickets` | case_id, employee_id, category, status, response, history | HR tickets with agent response |
| `policies` | id, title, body, category, country, version | 8 approved HR policies |
| `leave_balances` | employee_id, leave_type, balance, used, entitlement | Annual + sick per employee |
| `payroll` | employee_id, salary, currency, payment_date | Salary records |
| `approvals` | case_id, action, approver, reason, affects_pay | Approve/reject/send_back records |
| `audit_log` | case_id, run_id, step, actor, action, details | Every agent action logged |
| `projects` | name, owner, status, milestones, tasks | 3 projects |
| `milestones` | project_id, name, due_date, status | 6 milestones |
| `tasks` | project_id, name, owner, priority, status | 10 tasks |
| `subtasks` | milestone_id, name, status, blocked_reason | 5 subtasks (1 blocked) |
| `case_state` | case_id, status, step_number, tokens_used | Workflow state persistence |
| `case_history` | case_id, step_name, state_snapshot | Snapshots at each step |
| `provider_config` | provider, model_name, cost_per_token | LLM provider settings |
| `ticket_task` | ticket_id, task_id | Many-to-many |
| `ticket_project` | ticket_id, project_id | Many-to-many |
| `task_subtask` | task_id, subtask_id | Many-to-many |

---

## 7. Requirement Coverage

This system covers the following capstone requirement IDs:

| Area | IDs | Implementation |
|---|---|---|
| Ticket Management | TM1-TM7 | Chat + web form channels, full CRUD, SLA targets |
| Agents | AG1-AG10 | 9 agents, deterministic workflow, human approval, audit |
| Tools | IT1-IT5 | MCP server with 5 tools, access checks, citations |
| Models/Tokens | MT1-MT4 | Gemini with token tracking, cost per call |
| Safety | SP1-SP4 | Sanitization, code-enforced rules, audit log, PII masking |
| Testing | TR1-TR2, TR7 | 75 test cases, quality validation agent |
| Reliability | RO1-RO2, RO5 | Error handling, idempotency, audit trail |
| Fairness | AR1-AR4 | Self-approval block, backup escalation, challenge, dedup |
| Observability | OB1-OB4 | Traces, tokens, stop reasons, PII masking |
| Communication | CS1-CS7, CS10, CS12-CS15 | Workflow, messages, scratchpad, state, MCP, hooks |
| Architecture | AP1, AP3, AP5, AP7 | Decision matrix, comparison, memory, least-privilege |
| Development | AD1-AD2 | Claude Code with CLAUDE.md, named owner |
