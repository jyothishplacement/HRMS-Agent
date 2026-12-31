# HireDesk OpenAPI Specification (openspec.md)

## Base Path
`/mcp`

## Authentication
All API calls require MCP sign-in via `POST /mcp/signin`. Tokens are session-based with role-scoped access. Employees can only access their own data; managers see their direct reports; HR officers and administrators have full access.

## UI Integration
The API supports:
- **React UI**: 5-screen role-aware interface (Dashboard, Tickets, Chat, Agents, Telemetry)
- **Chatbot**: Primary conversational interface with 18 LLM-classified intents
- **Streamlit**: Backup interface for rapid prototyping
- **Direct API calls**: Programmatic access

## Error Responses
| Code | Message | Notes |
|------|---------|-------|
| 400 | Bad request — invalid inputs | Validate before retry |
| 401 | Unauthenticated — sign in required | Call /mcp/signin first |
| 403 | Forbidden — insufficient access or self-approval blocked (AR1) | Least-privilege enforced |
| 404 | Not found — ticket or employee does not exist | Check ID |
| 500 | Internal error — model or system unavailable | Retry; system degrades gracefully |

## Core Endpoints

### Authentication
| Method | Path | Description |
|--------|------|-------------|
| POST | `/mcp/signin` | Sign in with employee_id + role, returns token |
| POST | `/mcp/signout` | Sign out, invalidate token |

### Ticket Operations
| Method | Path | Description |
|--------|------|-------------|
| POST | `/mcp/tools/case_create` | Create a new HR ticket |
| POST | `/mcp/tools/case_update` | Update ticket: assign, comment, escalate, close, reopen, **approve, reject, send_back** |
| GET | `/mcp/tools/case_get/{case_id}` | Get full ticket with history and agent response |
| POST | `/mcp/tools/search` | Search tickets (RBAC-filtered by caller role) |
| GET | `/mcp/tools/approvals/{case_id}` | Get approval history for a ticket |
| POST | `/mcp/tools/run_workflow` | Run the full 9-agent LangGraph pipeline for a ticket |

### case_update Actions
The `action` parameter supports these values:
| Action | Roles | Description |
|--------|-------|-------------|
| `assign` | hr_officer, admin | Assign ticket to an HR user |
| `comment` | all (own ticket) | Add a comment |
| `escalate` | hr_officer, admin | Bump priority |
| `close` | hr_officer, admin | Close a ticket |
| `reopen` | employee (own), hr_officer, admin | Reopen a closed ticket |
| `change_priority` | hr_officer, admin | Change priority level |
| `approve` | hr_officer, payroll_officer, admin, manager | Approve a pending ticket (AR1: cannot approve own) |
| `reject` | hr_officer, payroll_officer, admin, manager | Reject a ticket with reason |
| `send_back` | hr_officer, payroll_officer, admin, manager | Return ticket for more info |

### HR Tools
| Method | Path | Description |
|--------|------|-------------|
| POST | `/mcp/tools/policy_search` | Search approved HR policies by keyword, category, country |
| POST | `/mcp/tools/leave_balance` | Check leave balance (own data; HR can check any) |
| POST | `/mcp/tools/payroll_lookup` | Payroll info (own data only; HR/payroll can check any) |

### Chatbot
| Method | Path | Description |
|--------|------|-------------|
| POST | `/mcp/bot/chat` | Process a message through 18-intent Gemini classifier + agent pipeline |
| GET | `/mcp/bot/suggestions` | Quick-reply suggestions based on employee context |

### Governance
| Method | Path | Description |
|--------|------|-------------|
| POST | `/mcp/governance/challenge` | Employee challenges a ticket outcome (AR3) |
| POST | `/mcp/governance/check_stale_approvals` | Escalate approvals pending > 4 hours (AR2) |
| POST | `/mcp/governance/dry_run` | Preview what agents would do without changing records (AR6) |
| GET | `/mcp/governance/agent_register` | List all 9 agents with owner, purpose, tools, version |
| GET | `/mcp/governance/alerts` | Active failure/cost alerts |
| POST | `/mcp/governance/acknowledge_alert` | Acknowledge an alert |
| GET | `/mcp/governance/budget` | Current token budget status |

### Telemetry
| Method | Path | Description |
|--------|------|-------------|
| GET | `/mcp/telemetry/audit_logs` | Agent activity audit logs |
| GET | `/mcp/telemetry/cache_stats` | LLM cache hit/miss metrics |
| GET | `/mcp/telemetry/notifications` | Employee notifications |
| GET | `/mcp/telemetry/employees` | Employee list (for dropdowns) |
| GET | `/mcp/telemetry/projects` | Project list with milestones/tasks |
| GET | `/mcp/telemetry/tasks` | Task list with parent project names |

### SLA
| Method | Path | Description |
|--------|------|-------------|
| GET | `/mcp/sla/status` | SLA status for a ticket |
| GET | `/mcp/sla/near_breach` | Tickets near SLA breach |
| GET | `/mcp/sla/targets` | SLA targets by priority |

## UI Screen → API Mapping

| Screen | API calls |
|--------|-----------|
| Dashboard | `search` (all tickets for stats) |
| Tickets | `case_create`, `case_update`, `case_get`, `search`, `approvals`, `run_workflow` |
| Chat | `bot/chat`, `bot/suggestions` |
| Agents | `telemetry/audit_logs` |
| Telemetry | `telemetry/audit_logs`, `telemetry/cache_stats`, `telemetry/notifications`, `governance/alerts` |

Authentication: `X-MCP-Token` header on all requests (except signin, signout, policy_search).

## Versioning
Current version: `2026-12`. All endpoints accessible at `/mcp/` base path.
