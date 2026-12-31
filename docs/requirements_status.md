# HireDesk Requirement Status Matrix

Each requirement ID with status: **working** (implemented with real Gemini LLM calls), **designed only** (planned but not built), or **not done**.

## 5.1 Ticket Management
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| TM1 | Core | working | Chatbot (18 intents) + React UI web form |
| TM2 | Core | working | Full ticket model with response column for agent output |
| TM3 | Core | working | Assign, reassign, comment, escalate, close, reopen, approve, reject, send_back |
| TM4 | Core | working | Attachment tracking in ticket history |
| TM5 | Core | working | Notifications on status changes and approvals |
| TM6 | Core | working | Multi-area flag detected by Triage Agent (LLM) |
| TM7 | Advanced | working | SLA targets in sla.py; SLA indicators in UI |

## 5.2 Views and Filtering
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| EV1-EV3 | Core | working | RBAC-enforced ticket search; role-aware visibility |
| PV1-PV3 | Core | working | Project data via API |
| UV1-UV2 | Core | working | Ticket search with owner filters |
| TV1-TV2 | Core | working | Task data via API with parent project |
| DV1-DV3 | Core | working | Date filtering with status tabs |
| SV1-SV2 | Core | working | Category/priority/status/approval filtering |

## 5.3 Project Management
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| PM1-PM4 | Core | working | Project Management Agent + API |
| PM5-PM7 | Advanced | designed only | Dependencies, workload reports planned |

## 5.4 Dashboards and Roles
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| DR1 | Core | working | 5 roles with role-aware navigation (3-5 screens per role) |
| DR2 | Core | working | Dashboard stats: open, overdue, urgent, pending approval |
| DR3 | Advanced | working | Telemetry tab: token/cost/cache/agent metrics (admin/HR only) |

## 5.5 Agents and Orchestration
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| AG1 | Core | working | 9 agents: 1 orchestrator + 8 specialized; 4 use Gemini LLM |
| AG2 | Core | working | LangGraph 9-node deterministic pipeline |
| AG3 | Core | working | Approve/reject/send_back via chatbot + UI; Approval table |
| AG4 | Core | working | Each agent has defined stopping condition |
| AG5 | Core | working | Orchestrator dispatches subagents; synthesize_node combines via LLM |
| AG6 | Advanced | working | Single orchestrator coordinates all 8 subagents |
| AG7 | Advanced | working | Quality Validation Agent (LLM) checks all outputs |
| AG8 | Advanced | working | SQLite checkpointer for crash recovery |
| AG9 | Core | working | Audit logs visible in Agents tab + chatbot agent_activity intent |
| AG10 | Core | working | Human takeover via approval interrupt |

## 5.5 Data Management
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| DM1-DM5 | Core | working | Invented data only; 17-table SQLite schema; 75 test cases |
| DM6 | Advanced | working | ProviderConfig in database |

## 5.6 Instructions, Information and Tools
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| IT1-IT5 | Core | working | Agent instructions, output validation, policy citations, MCP tools |
| IT6-IT7 | Advanced | designed only | Tool comparison, version control |

## 5.7 Models, Tokens and Cost
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| MT1 | Core | working | gemini-3.5-flash-lite justified for all LLM work |
| MT2 | Core | working | Real token counting via Gemini API; cost estimated per call |
| MT3 | Core | working | 5 token-saving options: routing, caching, on-demand loading, length limits, batch |
| MT4 | Core | working | Token/cost data in Telemetry tab |
| MT5 | Advanced | designed only | Token budget forecasting planned |

## 5.8 Reliability and Operations
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| RO1 | Core | working | Gemini errors caught with rule-based fallback |
| RO2 | Core | working | Idempotency check prevents duplicates |
| RO3-RO4 | Advanced | designed only | Degraded mode, surge protection planned |
| RO5 | Core | working | Full audit trail |

## 5.9 Testing and Release
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| TR1-TR2 | Core | working | 75 test cases with pass/fail rules |
| TR3-TR6 | Advanced | designed only | AI judges, config comparison, CI gates |
| TR7 | Core | working | Quality Validation Agent (LLM) pre-closure check |
| TR8 | Advanced | designed only | Per-agent quality metrics planned |

## 5.9 Safety, Security and Privacy
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| SP1-SP4 | Core | working | Input sanitization, code-enforced rules, least-privilege, audit log |
| SP5-SP7 | Advanced | designed only | Data masking, risk ranking, fairness checking |

## 5.10 AI-assisted Development
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| AD1-AD2 | Core | working | Claude Code + named owner |
| AD3-AD4 | Advanced | designed only | CI gates, team sharing |

## 5.11 Business and Handover
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| BH1 | Core | working | Business value documented |
| BH2-BH4 | Advanced | designed only | Decisions, service commitments, handover pack |

## 5.13 Telemetry and Observability
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| OB1-OB4 | Core | working | Full traces, real token metrics, stop reasons, PII masking |
| OB5-OB7 | Advanced | designed only | Trend dashboards, alerts, cross-run patterns |

## 5.14 Fairness, Access and Improvement
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| AR1 | Core | working | Self-approval blocked in code (hooks.py + server.py + bot.py) |
| AR2 | Core | working | 4-hour backup approver escalation (governance.py) |
| AR3 | Core | working | Challenge mechanism with reviewer assignment (governance.py + chatbot) |
| AR4-AR5 | Core | working | Duplicate detection, keyboard/screen reader support |
| AR6-AR10 | Advanced | designed only | Dry run, replay, agent register versioning, HR corrections, language |

## 5.15 Architecture Depth
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| AP1 | Core | working | Decision matrix: agent vs person vs both |
| AP3 | Core | working | Chatbot-first + 9-agent LangGraph + selective LLM |
| AP5 | Core | working | TicketState + CaseHistory snapshots |
| AP7 | Core | working | PreToolUse enforces ROLE_TOOL_ACCESS |
| AP2, AP4, AP6, AP8-AP10 | Advanced | designed only | Hosting comparison, failure points, tool loading, attacks |

## 5.16 Communication, State, Tools and Models
| ID | Level | Status | Notes |
|----|-------|--------|-------|
| CS1-CS7 | Core | working | Deterministic workflow, structured messages, scratchpad, state, IDs, MCP, tools |
| CS8 | Advanced | working | Model routing via MODELS dict in llm.py; gemini-3.5-flash-lite for all tiers |
| CS10 | Core | working | Batch processing with unique IDs |
| CS12-CS15 | Core | working | Injection testing, PreToolUse, PostToolUse, multi-session |
| CS9, CS11 | Advanced | designed only | Cache control, partial batch failures |

---
**Summary**: All core requirements working with real Gemini LLM calls. 9 agents (4 LLM + 5 rule-based). Chatbot-first with 18 intents. 5-screen React UI.
