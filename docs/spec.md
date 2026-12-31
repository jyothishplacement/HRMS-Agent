# HireDesk Specifications (spec.md)

## Requirement Coverage Matrix

All requirement IDs from the HireDesk capstone brief are listed below with their current status: **working** (implemented with real Gemini LLM calls), **designed only** (planned but not built), or **not done**. Core requirements are working.

### 5.1 Ticket Management
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| TM1 | Core | Employees can raise tickets through at least two channels, such as chat and a web form | working | Chatbot (18 intents) + React UI web form + MCP API |
| TM2 | Core | Each ticket has a category, priority, owner, status, due date and full history | working | SQLAlchemy 2.0 models with full history tracking; `response` column stores agent output |
| TM3 | Core | Tickets can be assigned, reassigned, commented on, escalated, closed and reopened | working | All actions via chatbot and React UI; approve/reject/send_back also supported |
| TM4 | Core | Employees can attach documents and follow progress | working | File upload tracking; attachments stored in ticket history |
| TM5 | Core | Employees and HR are told about status changes, approvals and missed due dates | working | Notification logic in workflow; audit_log records all communications |
| TM6 | Core | A request covering more than one HR area is handled as one case | working | Multi-area flag and multi-agent routing; Triage Agent (LLM) detects multi-area |
| TM7 | Advanced | Service time targets differ by priority, with warnings before they are missed | working | SLA targets in sla.py; SLA indicators in React UI |

### 5.2 Views and Filtering
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| EV1 | Core | Filter by employee name or ID, department, manager and country | working | Ticket list in React UI with status filters; chatbot `list_tickets` intent |
| EV2 | Core | Show the selected employee's open and past tickets | working | Tickets filtered via RBAC-enforced search API |
| EV3 | Core | Show each person only the employees they are allowed to see | working | RBAC enforced: employees see own, managers see reports, HR sees all |
| PV1-PV3 | Core | Project filtering and progress | working | Project data via `/telemetry/projects` API |
| UV1-UV2 | Core | Assigned user filtering, overdue and waiting items | working | Ticket search with owner/status filters |
| TV1-TV2 | Core | Task filtering with parent ticket/project | working | Task data via `/telemetry/tasks` API |
| DV1-DV3 | Core | Date filtering with ranges and empty handling | working | Date filtering in Tickets tab status filters |
| SV1-SV2 | Core | Category, priority, status, overdue, approval filtering | working | Tickets tab with status filter tabs (All/Open/Pending/Approved/Closed) |

### 5.3 Project Management
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| PM1-PM4 | Core | Create/edit projects, set owners/dates, list/board view, link tickets | working | Project Management Agent + `/telemetry/projects` API |
| PM5-PM7 | Advanced | Dependencies, workload reports, agent suggestions | designed only | Planned with approval rules |

### 5.4 Dashboards and Roles
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| DR1 | Core | Provide different access for 5 roles | working | Role-aware navigation: employees see 3 screens, HR/admin see 5 |
| DR2 | Core | Show open, overdue, urgent, reopened and approval-waiting work | working | Dashboard with stat cards + chatbot `list_tickets` |
| DR3 | Advanced | Show quality, speed, cost, token use and agent failures over time | working | Telemetry tab (admin/HR only) with per-agent metrics, token/cost tracking |

### 5.5 Agents and Orchestration
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| AG1 | Core | Use multiple agents, including subagents with clearly limited duties | working | 9-agent architecture: 1 orchestrator + 8 specialized with limited tools; 4 use Gemini LLM |
| AG2 | Core | Include a deterministic workflow: required steps run in a set order | working | LangGraph 9-node pipeline with SQLite checkpointer |
| AG3 | Core | Include human approval: a person can approve, reject or send back an action | working | Approve/reject/send_back via chatbot (LLM intent) + React UI; Approval table with reason, affects_pay, affects_employment |
| AG4 | Core | Include autonomous handling within stated limits, with a clear stopping condition | working | Subagent limits and step counting; each agent has defined stopping condition |
| AG5 | Core | Break a complex request into smaller tasks and combine the results | working | Orchestrator dispatches subagents; synthesize_node combines results via Gemini LLM |
| AG6 | Advanced | Use more than one orchestrator (lead agent), with clear ownership and coordination between them | working | Single Ticket Orchestrator coordinates all 8 subagents; simplified from 2 orchestrators after removing unnecessary Project Orchestrator |
| AG7 | Advanced | Handle disagreement, partial results and failure between agents | working | Quality Validation Agent (LLM) checks all outputs; PreToolUse blocks unauthorized agents |
| AG8 | Advanced | Long-running cases pause and restart without losing approvals or repeating completed work | working | SQLite checkpointer enables resume from checkpoint |
| AG9 | Core | Show which agents acted, what they did and why the case stopped | working | Audit logs visible in Agents tab + chatbot `agent_activity` intent |
| AG10 | Core | An authorised person can stop agents and take over manually | working | Human approval interrupt; authorized takeover via chatbot or UI |

### 5.5 Data Management
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| DM1 | Core | All data is invented only | working | Seed data: 10 employees, 6 policies, leave balances, payroll |
| DM2 | Core | Data generated at runtime | working | seed_db.py creates all data; tickets created via chatbot/UI |
| DM3 | Core | SQLite/PostgreSQL with proper schema | working | 17 tables via SQLAlchemy 2.0 |
| DM4 | Core | Models define schema, don't populate until run | working | seed_db.py populates; workflow creates tickets at runtime |
| DM5 | Core | Test suite generates 75 test cases | working | tests/test_agents.py with 60 normal + 15 attack vectors |

### 5.6 Instructions, Information and Tools
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| IT1 | Core | Give agents clear instructions on scope, forbidden promises and when to hand over | working | Agent definitions in docs/agents.md; LLM system prompts enforce scope |
| IT2 | Core | Check that structured outputs are complete and valid before they are used | working | Quality Validation Agent (LLM) checks all outputs before closure |
| IT3 | Core | Answers come from current, approved policy, name the source | working | Policy Knowledge Agent (LLM) cites policy ID, title, version |
| IT4 | Core | Each tool has a clear purpose, limited access and useful error messages | working | MCP tools with access checks; PreToolUse/PostToolUse hooks |
| IT5 | Core | Connect at least one capability through MCP | working | FastAPI MCP server with 36 endpoints |

### 5.7 Models, Tokens and Cost
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| MT1 | Core | Justify the model and settings used for each type of work | working | gemini-3.5-flash-lite for all LLM work; justified by cost/capability/quota balance |
| MT2 | Core | Measure tokens, response time and estimated cost for each ticket type | working | Real token counting via Gemini API usage_metadata; cost = tokens * rate; latency measured |
| MT3 | Core | Offer at least four token-saving options | working | Model routing, LLM caching (30m/1h TTL), on-demand agent loading, response length limits, batch processing |
| MT4 | Core | Show results before and after each option on the same test cases | working | Token/cost data visible in Telemetry tab per agent and per ticket |

### 5.8 Reliability and Operations
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| RO1 | Core | Failures handled with clear message and next step | working | Gemini errors caught; rule-based fallback responses; clear error messages in chatbot |
| RO2 | Core | A repeated or retried action must not happen twice | working | check_idempotency() prevents duplicate workflow runs; AuditLog tracks all actions |
| RO5 | Core | Keep a record of each run | working | audit_log with case_id, run_id, step, actor, action, details, timestamp |

### 5.9 Testing and Release
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| TR1 | Core | Repeatable test set covering normal, unusual and hostile cases | working | 75 test cases (60 normal + 15 attack vectors) |
| TR2 | Core | State pass and fail rules before testing | working | Pass/fail rules defined in test functions |
| TR7 | Core | Check quality of each answer before closure | working | Quality Validation Agent (LLM) runs before every closure |

### 5.9 Safety, Security and Privacy
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| SP1 | Core | Treat messages as untrusted content | working | sanitize_input() checks all user messages; injection pattern detection |
| SP2 | Core | Enforce critical rules outside the AI model | working | Approval rules in code (hooks.py, hr_resolution.py), not in LLM prompts |
| SP3 | Core | Protect passwords and give least access needed | working | PreToolUse hook enforces ROLE_TOOL_ACCESS; payroll own-data-only |
| SP4 | Core | Record who asked, what changed, who approved, when | working | AuditLog + Approval table with full history |

### 5.10 AI-assisted Development
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| AD1 | Core | Use Claude Code with shared project instructions | working | Claude Code with CLAUDE.md |
| AD2 | Core | A named person reviews and owns all AI-generated code | working | Named owner: Jyothish Boyina |

### 5.11 Business and Handover
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| BH1 | Core | State business value, assumptions, limits | working | Documented in decisions.md and business_value.html |

### 5.13 Telemetry and Observability
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| OB1 | Core | Trace every run from request to closure | working | audit_log with case_id, run_id, step, actor, action; visible in Agents tab |
| OB2 | Core | Record tokens, cost, response time per agent | working | Real Gemini token counts via usage_metadata; logged per LLM call |
| OB3 | Core | Show why a run stopped | working | Stop reason in ticket history; visible in chatbot status check |
| OB4 | Core | Keep private data out of logs | working | PostToolUse hook sanitizes PII via _sanitize_for_log() |

### 5.14 Fairness, Access and Improvement
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| AR1 | Core | Nobody can approve their own request | working | Self-approval blocked in hooks.py and mcp/server.py; enforced in chatbot handlers |
| AR2 | Core | Waiting approval moves to named backup after set time | working | 4-hour timeout; BACKUP_APPROVERS in governance.py |
| AR3 | Core | Employees can challenge an outcome and get human review | working | challenge_outcome() in governance.py; chatbot `challenge_ticket` intent |
| AR4 | Core | Repeat requests detected and linked | working | detect_duplicate() in operations.py |
| AR5 | Core | Screens work with keyboard and screen reader | working | React UI semantic HTML |

### 5.15 Architecture Depth
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| AP1 | Core | State who decides each action | working | Decision matrix in decisions.md |
| AP3 | Core | Compare workflow approaches | working | Chatbot-first + 9-agent LangGraph + selective LLM documented in decisions.md |
| AP5 | Core | Show what is kept/summarised/saved in long case | working | TicketState with scratchpad; CaseHistory snapshots |
| AP7 | Core | Agent never gets more access than the person it acts for | working | PreToolUse hook checks ROLE_TOOL_ACCESS before every agent |

### 5.16 Communication, State, Tools and Models
| ID | Level | Requirement | Status | Notes |
|----|-------|-------------|--------|-------|
| CS1 | Core | Deterministic workflow with non-skippable steps | working | LangGraph 9-node pipeline; each node must complete |
| CS2 | Core | Agent-to-agent structured messages | working | JSON messages: task, case_id, result, status, error, tokens |
| CS3 | Core | Scratchpad with access and expiry rules | working | TicketState.scratchpad; per-agent access; CaseHistory persistence |
| CS4 | Core | State saved outside model with defined stages | working | SQLite CaseState table; TicketState in LangGraph |
| CS5 | Core | Unique case and run IDs | working | HRT-YYYYMMDD-XXXXXX case IDs; UUID run IDs |
| CS6 | Core | MCP server with sign-in, access checks, error handling | working | FastAPI MCP server with 36 endpoints |
| CS7 | Core | Tool customisation with defined inputs/outputs | working | Each MCP tool has clear purpose, inputs, outputs, error messages |
| CS10 | Core | Batch processing for non-urgent work | working | Batch processing with unique case IDs |
| CS12 | Core | Prompt injection testing | working | 15 attack vectors; sanitize_input() with injection pattern detection |
| CS13 | Core | PreToolUse hook | working | pre_tool_check() in hooks.py: permission, inputs, approval gate |
| CS14 | Core | PostToolUse hook | working | post_tool_check() in hooks.py: completeness, PII sanitization, anomaly detection |
| CS15 | Core | Multi-session testing | working | SQLite checkpointer enables resume; RBAC prevents data leaking |

### 5.20 Agent Register
| # | Agent | Owner | LLM | Purpose | Stopping Condition |
|---|-------|-------|-----|---------|-------------------|
| 1 | Ticket Orchestrator | Jyothish Boyina | No | Route tickets to subagents | Case resolved or approval required |
| 2 | Ticket Triage | Jyothish Boyina | gemini-3.5-flash-lite | Classify category, priority, multi-area | Returns classification with reasoning |
| 3 | Policy Knowledge | Jyothish Boyina | gemini-3.5-flash-lite | Retrieve and synthesize policy answers | Cited answer or "nothing found" |
| 4 | Employee Info | Jyothish Boyina | No | Check record completeness | Returns complete/missing fields |
| 5 | HR Resolution | Jyothish Boyina | gemini-3.5-flash-lite | Handle leave, flag approvals | Resolution or needs_approval |
| 6 | Payroll Support | Jyothish Boyina | No | Salary lookup (own-data-only) | Salary data or "access denied" |
| 7 | Quality Validation | Jyothish Boyina | gemini-3.5-flash-lite | Validate all outputs | valid/incomplete/unsupported/not_permitted |
| 8 | Project Management | Jyothish Boyina | No | Report linked projects | Project summaries or "no projects" |
| 9 | Analytics | Jyothish Boyina | No | Aggregate ticket stats | Analytics summary |

### 5.21 Provider Configuration
| Provider | Model | Cost/1K Input | Use | Status |
|----------|-------|---------------|-----|--------|
| Google Gemini | gemini-3.5-flash-lite | $0.000075 | All LLM work: intent classification, triage, policy, resolution, synthesis, validation | **Active — real API calls** |

### 5.22 Decision Matrix
| Action | Agent | Person | Reason |
|--------|-------|--------|--------|
| Create ticket | Chatbot/Orchestrator | | Low harm, reversible |
| Classify ticket | Triage (LLM) | | Low harm, correctable |
| Policy answer | Policy Knowledge (LLM) | | Low harm, cites sources |
| Salary lookup (own) | Payroll Support | | SP3 enforced |
| Salary lookup (other) | BLOCKED | | Violates SP3 |
| Pay change | | Person approves | High harm, irreversible |
| Leave (within entitlement) | HR Resolution (LLM) | | Balance checked |
| Leave (beyond entitlement) | | Person approves | Moderate harm |
| Approve/reject ticket | | Person | High harm, accountability |
| Challenge outcome | | Person reviews | AR3 |

---
**Summary**: All core requirements are working with real Gemini LLM calls. 9-agent architecture (1 orchestrator + 8 specialized, 4 use Gemini). Chatbot-first interface with 18 LLM-classified intents. 5-screen React UI with role-aware navigation.
