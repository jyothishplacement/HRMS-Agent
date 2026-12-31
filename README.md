# HireDesk — AI-Powered HR Ticket & Project Management System

HireDesk is a multi-agent HR management platform that uses Google Gemini LLMs and a LangGraph workflow engine to automatically classify, route, process, and resolve employee HR tickets. It features a conversational AI chatbot, role-based access control, human-in-the-loop approvals, and full observability.

---

## End-to-End Architecture

### High-Level System Diagram

```
┌──────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACES                              │
│                                                                      │
│  ┌──────────────────────────┐         ┌─────────────────────┐        │
│  │  React + Vite Frontend  │         │  MCP STDIO Server   │        │
│  │  (11 tabs)              │         │  (CLI / external)   │        │
│  └────────────┬────────────┘         └──────────┬──────────┘        │
│               │ HTTP                             │ JSON-RPC          │
└───────────┼────────────────────┼───────────────────────┼────────────┘
            │                    │                       │
            ▼                    ▼                       ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      API / SERVICE LAYER                             │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │                   FastAPI MCP Server (mcp/server.py)           │  │
│  │  Endpoints:                                                    │  │
│  │  POST /mcp/bot/chat          ← Conversational AI chatbot      │  │
│  │  POST /mcp/tools/case_create ← Create tickets                 │  │
│  │  POST /mcp/tools/case_update ← Approve/reject/escalate/close  │  │
│  │  POST /mcp/tools/run_workflow← Run 9-agent pipeline           │  │
│  │  POST /mcp/tools/search      ← Search tickets                 │  │
│  │  POST /mcp/tools/policy_search                                 │  │
│  │  POST /mcp/tools/leave_balance                                 │  │
│  │  POST /mcp/tools/payroll_lookup                                │  │
│  │  POST /mcp/governance/*      ← Dry-run, challenge, alerts     │  │
│  │  GET  /mcp/telemetry/*       ← Audit logs, cache, tasks       │  │
│  │  GET  /mcp/sla/*             ← SLA status, near-breach        │  │
│  │  POST /mcp/signin            ← Token-based auth               │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  Auth: X-MCP-Token header, session-based RBAC                        │
│  CORS: enabled for all origins (dev mode)                            │
└──────────────────────┬───────────────────────────────────────────────┘
                       │
          ┌────────────┼────────────┐
          ▼            ▼            ▼
┌──────────────┐ ┌──────────┐ ┌──────────────────┐
│   Chat Bot   │ │ Workflow │ │ Direct DB/CRUD   │
│  (src/bot.py)│ │ Engine   │ │ Operations       │
└──────┬───────┘ └────┬─────┘ └──────────────────┘
       │              │
       ▼              ▼
```

---

### Component Breakdown

#### 1. User Interfaces

**React + Vite Frontend** (`ui/`)
- 11 tabs: Dashboard, Tickets, Chat, Employees, Projects, Assigned User, Tasks, Date, Status/Priority, Agent Activity, Search, Telemetry
- Communicates with the FastAPI backend over HTTP
- `AuthContext` manages login state

**MCP STDIO Server** (`mcp/mcp_stdio.py`)
- JSON-RPC interface for external tool integration (e.g., Claude Desktop, CLI tools)

---

#### 2. AI Chatbot (`src/bot.py`)

The primary conversational interface. Handles 18 intents via Gemini-powered intent classification.

```
User Message
    │
    ▼
┌───────────────────────────┐
│  Input Sanitization (SP1) │  ← Prompt injection / SQL injection detection
└────────────┬──────────────┘
             ▼
┌───────────────────────────┐
│  Intent Classification    │  ← Gemini LLM (flash tier)
│  (18 intents)             │     Cached 30 min (CS9)
└────────────┬──────────────┘
             ▼
┌───────────────────────────┐
│  Intent Handler Dispatch  │  ← INTENT_HANDLERS registry
└────────────┬──────────────┘
             │
    ┌────────┼────────┬──────────┬──────────┬──────────┐
    ▼        ▼        ▼          ▼          ▼          ▼
 greeting  create   check     approve    policy    escalate
           ticket   status    /reject    question  to human
             │                  │
             ▼                  ▼
        Run 9-Agent         RBAC check
        Workflow            → DB update
             │              → Notification
             ▼
        Return AI
        response
```

**18 Intents:**

| Intent | Who | What happens |
|--------|-----|-------------|
| `greeting` | All | Role-aware welcome with capability menu |
| `create_ticket` | All | Creates ticket → runs 9-agent pipeline → shows response |
| `check_status` | All | Shows ticket detail + agent response |
| `list_tickets` | All | Lists my tickets / all / pending (role-aware) |
| `approve_ticket` | HR/Admin | Approves a pending ticket |
| `reject_ticket` | HR/Admin | Rejects a ticket with reason |
| `send_back_ticket` | HR/Admin | Returns ticket for more info |
| `challenge_ticket` | Employee | Challenges a decision, assigns human reviewer |
| `close_ticket` | HR/Admin | Closes a ticket |
| `reopen_ticket` | All | Reopens a closed ticket |
| `escalate_ticket` | All | Bumps priority to urgent |
| `reassign_ticket` | HR/Admin | Reassigns to another HR user |
| `agent_activity` | All | Shows which agents handled a ticket |
| `policy_question` | All | Searches policies → Gemini synthesizes answer |
| `leave_balance` | All | Shows remaining leave days |
| `payroll_info` | All | Shows own salary info |
| `escalate_human` | All | Creates high-priority ticket for HR |
| `general_question` | All | Gemini answers any HR question |

---

#### 3. Multi-Agent Workflow Engine (`src/workflow.py`)

A **LangGraph StateGraph** with 9 nodes, SQLite checkpointing, and conditional branching.

```
START
  │
  ▼
┌──────────┐    ┌──────────┐    ┌──────────────┐    ┌──────────┐
│  INTAKE  │───▶│  TRIAGE  │───▶│ EMPLOYEE_INFO│───▶│  ROUTE   │
│          │    │ (Agent 3)│    │  (Agent 5)   │    │ (Agent 1)│
│ Load     │    │ Gemini   │    │ DB lookup    │    │ Pick     │
│ ticket,  │    │ classify │    │ verify       │    │ subagents│
│ sanitize,│    │ category,│    │ identity     │    │ based on │
│ dup check│    │ priority │    │              │    │ category │
└──────────┘    └──────────┘    └──────────────┘    └──────────┘
                                                          │
                                                          ▼
┌───────────────────────────────────────────────────────────────────┐
│                    EXECUTE SUBAGENTS                               │
│                                                                   │
│  For each needed agent:                                           │
│  ┌─────────────────┐  ┌────────────────┐  ┌────────────────────┐ │
│  │ PreToolUse Hook │─▶│  Run Agent     │─▶│  PostToolUse Hook  │ │
│  │ (CS13)          │  │                │  │  (CS14)            │ │
│  │ - Permission    │  │ policy_knowledge│  │ - Completeness     │ │
│  │ - Input check   │  │ hr_resolution  │  │ - PII masking      │ │
│  │ - Approval gate │  │ payroll_support│  │ - Anomaly detect   │ │
│  │ - Injection scan│  │ project_mgmt   │  │ - Cross-emp check  │ │
│  └─────────────────┘  └────────────────┘  └────────────────────┘ │
│                                                                   │
│  → Write summary to Scratchpad (CS3)                              │
│  → Flag needs_approval / needs_review                             │
└───────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────┐    ┌──────────────┐    ┌────────────────────────┐
│   VALIDATE   │───▶│  SYNTHESIZE  │───▶│  CONDITIONAL BRANCH    │
│  (Agent 8)   │    │              │    │                        │
│  Quality     │    │ Gemini LLM   │    │  needs_approval?       │
│  checks on   │    │ combines all │    │    YES → APPROVE node  │
│  all agent   │    │ agent results│    │    NO  → CLOSE node    │
│  outputs     │    │ into final   │    └───────────┬────────────┘
│              │    │ employee     │                 │
│              │    │ response     │                 ▼
│              │    │              │          ┌──────────┐
│              │    │ Forbidden    │          │  CLOSE   │
│              │    │ promise scan │          │          │
└──────────────┘    └──────────────┘          │ Set final│
                                              │ status,  │
                                              │ notify   │
                                              │ employee │
                                              └────┬─────┘
                                                   │
                                                   ▼
                                                  END
```

**Shared State** — `TicketState` (Pydantic model) flows through every node:
- `case_id`, `run_id`, `employee_id`, `category`, `priority`
- `needed_agents`, `agent_results`, `validation_result`
- `needs_human_approval`, `final_response`, `history`
- `total_tokens`, `total_cost`

**Checkpointing** — LangGraph `SqliteSaver` persists state to `data/checkpoints.sqlite`, enabling crash recovery and resume.

---

#### 4. The 9 Agents

| # | Agent | File | LLM | Purpose |
|---|-------|------|-----|---------|
| 1 | **Ticket Orchestrator** | `src/agents/ticket_orchestrator.py` | Gemini (flash) | LLM analyzes ticket content, picks agents, decides approval. Deterministic guardrails enforce hard rules. Falls back to rule-based if LLM fails |
| 2 | **Ticket Triage** | `src/agents/ticket_triage.py` | Gemini (flash) | LLM-classifies category, priority, multi-area flag. 30-min cache |
| 3 | **Employee Info** | `src/agents/employee_info.py` | No | Verifies employee identity and record completeness from DB |
| 4 | **Policy Knowledge** | `src/agents/policy_knowledge.py` | Gemini (pro) | Retrieves policies by country/category, synthesizes cited answers. 1-hour cache |
| 5 | **HR Resolution** | `src/agents/hr_resolution.py` | Gemini (pro) | Handles leave, joining, access requests. Flags approval-required actions |
| 6 | **Payroll Support** | `src/agents/payroll_support.py` | No | Salary lookup with strict own-data-only access control |
| 7 | **Quality Validation** | `src/agents/quality_validation.py` | Gemini (flash) | Validates all agent outputs for failures, missing approvals, data leaks |
| 8 | **Project Management** | `src/agents/project_management.py` | No | Reports linked projects with milestone/task detail |
| 9 | **Analytics** | `src/agents/analytics.py` | No | Aggregates ticket stats by status/category/priority |

**Agent routing by category** (`ticket_orchestrator.py`):

| Category | Agents Invoked |
|----------|---------------|
| leave | triage → policy_knowledge → hr_resolution |
| salary | triage → payroll_support → hr_resolution |
| policy / policy_question | triage → policy_knowledge |
| joining / leaving / access | triage → employee_info → hr_resolution |
| workplace_concern | triage → employee_info → hr_resolution |

All routes append `quality_validation` as the final check.

**Approval routing by category** — who approves, resolved by the orchestrator:

| Category | Approver Role | Assignment Logic |
|----------|--------------|-----------------|
| leave | Manager | Employee's direct manager (from `manager_id`) |
| access | Manager | Employee's direct manager (from `manager_id`) |
| salary | Payroll Officer | Country match → workload tiebreaker → fallback |
| leaving | HR Officer | Country match → workload tiebreaker → fallback |
| joining | HR Officer | Country match → workload tiebreaker → fallback |
| workplace_concern | HR Officer | Country match (skip manager — sensitive) |
| policy | None | Auto-resolved, no approval needed |

**Escalation chain** (if primary approver doesn't act within 4 hours):

```
Manager → HR Officer → Admin
Payroll Officer → HR Officer → Admin
```

---

#### 5. LLM Layer (`src/llm.py`)

```
Agent code
    │
    │  call_gemini(prompt, model_tier="pro")
    ▼
┌───────────────────────────────────┐
│          Model Router             │
│                                   │
│  MODELS = {                       │
│    "flash": "gemini-3.5-flash-lite"│
│    "lite":  "gemini-3.5-flash-lite"│
│    "pro":   "gemini-3.5-flash-lite"│
│  }                                │
│                                   │
│  model_tier → model_name          │
└──────────────┬────────────────────┘
               │
               ▼
┌───────────────────────────────────┐
│     Google Gemini API             │
│     (google-genai SDK)            │
│                                   │
│  client.models.generate_content() │
└──────────────┬────────────────────┘
               │
               ▼
┌───────────────────────────────────┐
│   Response + Metadata             │
│   - text                          │
│   - input_tokens, output_tokens   │
│   - cost_estimate                 │
│   - latency_ms                    │
│   - error                         │
│                                   │
│   → Logged to AuditLog table      │
└───────────────────────────────────┘
```

**Two call variants:**
- `call_gemini()` — returns raw text response
- `call_gemini_json()` — returns parsed JSON (strips markdown fences)

**Model tier usage by agent:**

| Agent | Tier | Why |
|-------|------|-----|
| Ticket Triage | `flash` | Fast classification |
| Policy Knowledge | `pro` | Deeper reasoning for policy answers |
| HR Resolution | `pro` | Complex HR actions |
| Quality Validation | `flash` | Simple pass/fail checks |
| Synthesize (workflow) | `pro` | Final employee-facing response |
| Bot (chatbot) | `flash` | Intent classification and general chat |

Currently all tiers route to `gemini-3.5-flash-lite`. The model routing structure supports differentiation by changing the `MODELS` dict and adding per-model cost entries.

---

#### 6. Database Layer

**ORM**: SQLAlchemy 2.0 with `DeclarativeBase`
**Dev**: SQLite (`hiredesk.db`)
**Prod**: PostgreSQL (via `DATABASE_URL` env var)

```
┌───────────────────────────────────────────────────────────────┐
│                      DATABASE SCHEMA                          │
│                                                               │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │ employees │  │   tickets    │  │  approvals   │           │
│  │          ◀──┤ employee_id  │  │  case_id     │           │
│  │ id (PK)  │  │ case_id (UK) │──▶  action      │           │
│  │ name     │  │ category     │  │  approver    │           │
│  │ dept     │  │ priority     │  │  affects_pay │           │
│  │ role     │  │ status       │  │  status      │           │
│  │ country  │  │ response     │  └──────────────┘           │
│  │ manager  │  │ history JSON │                              │
│  └──────────┘  └──────────────┘                              │
│                                                               │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │ policies │  │leave_balances│  │   payroll    │           │
│  │ id (PK)  │  │ employee_id  │  │ employee_id  │           │
│  │ title    │  │ leave_type   │  │ salary       │           │
│  │ body     │  │ balance      │  │ currency     │           │
│  │ category │  │ entitlement  │  │ payment_date │           │
│  │ country  │  │ year         │  └──────────────┘           │
│  │ version  │  └──────────────┘                              │
│  └──────────┘                                                │
│                                                               │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │ projects │  │  milestones  │  │    tasks     │           │
│  │ id (PK)  │  │ project_id   │  │ project_id   │           │
│  │ name     │  │ name         │  │ name         │           │
│  │ owner    │  │ due_date     │  │ priority     │           │
│  │ status   │  │ status       │  │ status       │           │
│  └──────────┘  └──────────────┘  │ owner        │           │
│                                   └──────────────┘           │
│  ┌──────────┐  ┌──────────────┐                              │
│  │subtasks  │  │ audit_log    │  ┌───────────────┐           │
│  │milestone │  │ (immutable)  │  │  case_state   │           │
│  │name      │  │ case_id      │  │ (workflow     │           │
│  │status    │  │ run_id       │  │  checkpoint)  │           │
│  │blocked_by│  │ step/actor   │  │  scratchpad   │           │
│  └──────────┘  │ action       │  │  tokens/cost  │           │
│                │ timestamp    │  └───────────────┘           │
│                └──────────────┘                              │
│                                                               │
│  ┌───────────────┐  ┌──────────────┐                         │
│  │ case_history  │  │provider_config│                         │
│  │ (step         │  │ model pricing │                         │
│  │  snapshots)   │  └──────────────┘                         │
│  │ state JSON    │                                            │
│  └───────────────┘                                            │
│                                                               │
│  Many-to-many: ticket_task, ticket_project, task_subtask      │
└───────────────────────────────────────────────────────────────┘
```

---

#### 7. Security & Access Control

**RBAC Roles**: `employee`, `manager`, `hr_officer`, `payroll_officer`, `admin`

```
┌─────────────────────────────────────────────────────────────────┐
│                    SECURITY LAYERS                               │
│                                                                 │
│  Layer 1: API Auth                                              │
│  ├── Token-based session (X-MCP-Token header)                   │
│  ├── Middleware blocks unauthenticated /mcp/* requests           │
│  └── Open paths: signin, signup, signout, search, docs           │
│                                                                 │
│  Layer 2: RBAC                                                  │
│  ├── Role → permitted tools mapping (hooks.py)                  │
│  ├── Cross-employee data block (payroll, tickets)               │
│  ├── Manager sees own + direct-report tickets only              │
│  └── Employee sees own data only                                │
│                                                                 │
│  Layer 3: Input Sanitization (SP1)                              │
│  ├── Prompt injection detection (regex patterns)                │
│  ├── SQL injection detection                                    │
│  ├── XSS / script tag detection                                 │
│  └── Field length truncation (5000 char max)                    │
│                                                                 │
│  Layer 4: PreToolUse Hook (CS13)                                │
│  ├── Permission check per agent invocation                      │
│  ├── Cross-employee access block                                │
│  ├── Approval gate for pay/employment changes                   │
│  └── Input validation + injection scan                          │
│                                                                 │
│  Layer 5: PostToolUse Hook (CS14)                               │
│  ├── Result completeness check (agent, case_id, status)         │
│  ├── Cross-employee data leak detection                         │
│  ├── PII masking before audit logging                           │
│  └── Anomaly detection (oversized results)                      │
│                                                                 │
│  Layer 6: Output Safety                                         │
│  ├── Forbidden promise scan (IT1) — salary/promotion/terminate  │
│  ├── Self-approval block (AR1) — nobody approves own ticket     │
│  └── PII masking in all log output (OB4)                        │
│                                                                 │
│  Layer 7: Human Escalation                                      │
│  ├── Workplace concerns always escalate                         │
│  ├── Pay/employment changes require human approval              │
│  └── Employee can always request a human (escalate_human)       │
└─────────────────────────────────────────────────────────────────┘
```

---

#### 8. Governance & Compliance

| Feature | Code Reference | Description |
|---------|---------------|-------------|
| **Backup Approver (AR2)** | `governance.py` | Tickets pending > 4 hours auto-escalate up the role chain (manager → HR → admin) |
| **Challenge Mechanism (AR3)** | `governance.py` | Employees can dispute closed/approved decisions; assigned to human reviewer |
| **Agent Register (AR8)** | `governance.py` | Full registry of all 9 agents with owner, version, tools, LLM usage, retirement date |
| **Dry-Run Mode (AR6)** | `governance.py` | Simulate workflow without changing records — shows which agents would run |
| **Token Budget (MT5)** | `governance.py` | Per-ticket (2000 tokens) and daily (100K tokens) budget enforcement |
| **Failure Alerts (OB6)** | `governance.py` | Consecutive failure detection, cost spikes, budget overruns → alerts |
| **Handover Rules (IT1)** | `sla.py` | Category → human escalation mapping (workplace concern, salary change, leaving) |
| **Forbidden Promises (IT1)** | `sla.py` | Scan AI responses for promises about pay, promotion, termination |

---

#### 9. Operational Capabilities

| Feature | Code Reference | Description |
|---------|---------------|-------------|
| **Input Sanitization (SP1)** | `operations.py` | Prompt/SQL/XSS injection detection + field truncation |
| **PII Masking (SP5/OB4)** | `operations.py` | SSN, card numbers, emails masked in logs |
| **Duplicate Detection (AR4)** | `operations.py` | Same-employee ticket dedup within 24-hour window (exact + fuzzy match) |
| **Idempotency (RO2)** | `operations.py` | Prevents reprocessing completed case+run combinations |
| **Scratchpad (CS3)** | `operations.py` | Per-case agent notes with TTL expiry (72 hours, 10KB max) |
| **Batch Processing (CS10)** | `operations.py` | Queue non-urgent tickets for deferred batch workflow execution |
| **Notifications (TM5)** | `operations.py` | In-app notifications for ticket events (created, approved, rejected, closed) |
| **Response Cache (CS9)** | `cache.py` | TTL-based caching per agent (policy 1h, triage 30m, synthesis 15m). Never caches payroll/employee data |
| **SLA Targets (TM7)** | `sla.py` | Priority-based SLA (urgent: 15min reply / 4h resolve → low: 4h reply / 72h resolve) |
| **SLA Monitoring** | `sla.py` | Near-breach detection with 80% warning threshold |
| **User-Facing Errors (RO1)** | `sla.py` | Friendly error messages with next-step guidance for every error type |
| **Token Savings (MT3/MT4)** | `sla.py` | Configurable cost optimization strategies (model routing, caching, compression) |

---

#### 10. Observability

**Audit Log** — Every action across the system is recorded:
- Agent invocations, LLM calls, hook checks, cache events
- Case ID + Run ID + Step + Actor + Action + Details + Timestamp
- Immutable append-only table with composite index

**Telemetry Dashboard** (admin/HR only):
- Agent call counts and distribution
- LLM token usage, cost breakdown by model
- Average latency per call
- Cache hit rate and performance
- Hook activity (checks vs. blocks)
- Recent errors and notifications

---

### Request Lifecycle — Complete Flow

```
1. Employee sends "I need 3 days of leave next week" via Chat UI
                │
2. POST /mcp/bot/chat
                │
3. Input sanitized (SP1) → injection scan
                │
4. Gemini classifies intent → "create_ticket" (confidence: 0.92)
                │
5. Duplicate check (AR4) → no match within 24h
                │
6. Ticket created: HRT-20261230-A1B2C3 (category: leave, priority: medium)
                │
7. SLA due date set: medium → 24h resolution (TM7)
                │
8. Workflow pipeline starts (run_id: uuid)
   │
   ├─ INTAKE: load ticket, sanitize, check duplicates
   ├─ TRIAGE (Agent 3): Gemini classifies → leave, medium, single-area
   ├─ EMPLOYEE INFO (Agent 5): verify employee record
   ├─ ROUTE (Agent 1): orchestrator picks [policy_knowledge, hr_resolution]
   │  └─ Resolves approver: leave → manager M001 (employee's manager, same country)
   ├─ EXECUTE SUBAGENTS:
   │  ├─ PreToolUse(policy_knowledge) → allowed
   │  ├─ PolicyKnowledge (Agent 4): Gemini searches leave policy, cites sources
   │  ├─ PostToolUse → PII masked, result logged
   │  ├─ PreToolUse(hr_resolution) → allowed
   │  ├─ HRResolution (Agent 6): checks leave balance, generates response
   │  ├─ PostToolUse → validated
   │  └─ Scratchpad updated for each agent
   ├─ VALIDATE (Agent 8): checks all outputs for completeness, no failures
   ├─ SYNTHESIZE: Gemini combines all agent results into employee-facing response
   │  └─ Forbidden promise scan (IT1) → clean
   ├─ CONDITIONAL: needs_approval? No (leave + medium priority)
   └─ CLOSE: status → closed, employee notified
                │
9. Bot returns: "Your leave request has been processed. Based on company
   policy (Leave Policy v2.3), you have 15 days remaining..."
                │
10. Audit log: 15+ entries tracking every step, agent, LLM call, and cost
```

---

### API Endpoints (40+ total)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/mcp/signin` | Sign in with employee ID + password |
| POST | `/mcp/signup` | Register new employee (auto-login, role: employee) |
| POST | `/mcp/signout` | Invalidate session |
| POST | `/mcp/tools/search` | Search tickets (RBAC-filtered) |
| POST | `/mcp/tools/case_create` | Create ticket |
| POST | `/mcp/tools/case_update` | Update ticket (assign/comment/escalate/close/reopen/approve/reject/send_back) |
| GET | `/mcp/tools/case_get/{id}` | Get ticket details |
| GET | `/mcp/tools/approvals/{id}` | Get approval history for a ticket |
| POST | `/mcp/tools/policy_search` | Search policies |
| POST | `/mcp/tools/leave_balance` | Check leave balance |
| POST | `/mcp/tools/payroll_lookup` | Payroll info (own-data-only) |
| POST | `/mcp/tools/run_workflow` | Run full 9-agent pipeline |
| POST | `/mcp/bot/chat` | Chatbot endpoint (18 intents) |
| GET | `/mcp/bot/suggestions` | Context-aware quick replies |
| POST | `/mcp/governance/challenge` | Challenge a ticket outcome |
| POST | `/mcp/governance/dry_run` | Simulate workflow without changes |
| POST | `/mcp/governance/check_stale_approvals` | Escalate stale approvals |
| GET | `/mcp/governance/agent_register` | List all 9 agents with metadata |
| GET | `/mcp/governance/alerts` | Active failure/cost alerts |
| POST | `/mcp/governance/acknowledge_alert` | Acknowledge an alert |
| GET | `/mcp/governance/budget` | Token budget status |
| GET | `/mcp/telemetry/audit_logs` | Agent activity logs |
| GET | `/mcp/telemetry/cache_stats` | Cache hit/miss metrics |
| GET | `/mcp/telemetry/notifications` | Notification log |
| GET | `/mcp/telemetry/tasks` | Task list with project info |
| GET | `/mcp/telemetry/employees` | Employee directory |
| GET | `/mcp/telemetry/projects` | Projects with milestones/tasks |
| GET | `/mcp/sla/status` | SLA status for a ticket |
| GET | `/mcp/sla/near_breach` | Tickets approaching SLA breach |
| GET | `/mcp/sla/targets` | SLA target configuration |
| GET | `/mcp/tokens/savings` | Token saving options |
| GET | `/mcp/tokens/agent_scope` | Agent permitted/forbidden actions |
| GET | `/mcp/tokens/handover_rules` | Human escalation rules |

---

### Technology Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11+ |
| Workflow Engine | LangGraph (StateGraph + SqliteSaver) |
| LLM | Google Gemini (gemini-3.5-flash-lite via google-genai SDK) |
| API Server | FastAPI + Uvicorn |
| Database | SQLite (dev) / PostgreSQL (prod) with SQLAlchemy 2.0 |
| Frontend | React + Vite (11 component tabs) |
| Auth | Token-based session with RBAC (5 roles) |
| MCP | FastAPI endpoints + STDIO JSON-RPC server |

---

### Project Structure

```
HRMS Agent/
├── start.py                 # One-command startup (backend + frontend)
├── seed_db.py               # Database seeding with test data
├── CLAUDE.md                # Project rules and conventions
├── requirements.txt         # Python dependencies
├── .env                     # API keys (GEMINI_API_KEY)
│
├── src/                     # Python source code
│   ├── auth.py              # Password hashing + verification (salted SHA-256)
│   ├── bot.py               # AI Chatbot (18 intents, Gemini classification)
│   ├── workflow.py           # LangGraph 9-agent pipeline
│   ├── llm.py               # Gemini client with model routing + cost tracking
│   ├── database.py          # SQLAlchemy engine, session, audit models
│   ├── DatabaseModels.py    # ORM models (Ticket, Employee, Policy, etc.)
│   ├── hooks.py             # PreToolUse / PostToolUse security hooks
│   ├── governance.py        # Approvals, challenges, agent register, budgets
│   ├── operations.py        # Sanitization, dedup, idempotency, scratchpad
│   ├── sla.py               # SLA targets, forbidden promises, error messages
│   ├── cache.py             # TTL-based response cache with observability
│   │
│   └── agents/              # 9 specialized agents
│       ├── ticket_orchestrator.py    # Agent 1: routing
│       ├── ticket_triage.py          # Agent 3: classification (LLM)
│       ├── employee_info.py          # Agent 5: identity verification
│       ├── policy_knowledge.py       # Agent 4: policy Q&A (LLM)
│       ├── hr_resolution.py          # Agent 6: HR actions (LLM)
│       ├── payroll_support.py        # Agent 7: salary lookup
│       ├── quality_validation.py     # Agent 8: output validation (LLM)
│       ├── project_management.py     # Agent 9: project reports
│       └── analytics.py              # Agent 10: ticket statistics
│
├── mcp/                     # MCP server layer
│   ├── server.py            # FastAPI endpoints (40+ routes)
│   └── mcp_stdio.py         # STDIO JSON-RPC server for external tools
│
├── ui/                      # React frontend
│   ├── src/
│   │   ├── App.jsx          # Main app with tab navigation
│   │   ├── api.js           # API client for FastAPI backend
│   │   ├── context/AuthContext.jsx
│   │   └── components/      # 11 tab components
│   │       ├── TicketTab.jsx
│   │       ├── ChatBot.jsx
│   │       ├── EmployeeTab.jsx
│   │       ├── ProjectTab.jsx
│   │       ├── TaskTab.jsx
│   │       ├── AssignedTab.jsx
│   │       ├── DateTab.jsx
│   │       ├── StatusTab.jsx
│   │       ├── AgentActivityTab.jsx
│   │       ├── SearchTab.jsx
│   │       └── TelemetryTab.jsx
│   └── vite.config.js
│
├── tests/                   # Test suite
│   ├── test_cases.py        # 75 test cases
│   └── test_agents.py       # Agent unit tests
│
├── data/                    # Test data only (never real employee data)
├── docs/                    # Design documents and requirements
└── evidence/                # Evidence pack generator
```

---

### Quick Start

```bash
# 1. Install dependencies
python start.py --install

# 2. Set your Gemini API key in .env
echo GEMINI_API_KEY=your-key-here > .env

# 3. Start everything (seeds DB on first run, launches backend + frontend)
python start.py

# Other commands:
python start.py --seed       # Re-seed database
python start.py --backend    # Backend only
python start.py --test       # Run 75 test cases
python start.py --bot        # Test chatbot interactively
python start.py --mcp        # Test MCP stdio server
```

**URLs after startup:**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

**Login credentials** (13 employees, password = employee ID in lowercase):

| ID | Password | Role | Country |
|----|----------|------|---------|
| `E001` | `e001` | Employee | US |
| `E002` | `e002` | Employee | US |
| `E003` | `e003` | HR Officer | UK |
| `E004` | `e004` | Employee | India |
| `E005` | `e005` | Employee | India |
| `M001` | `m001` | Manager | US |
| `M002` | `m002` | Manager | UK |
| `HR001` | `hr001` | HR Officer | UK |
| `HR002` | `hr002` | HR Officer | India |
| `HR003` | `hr003` | HR Officer | US |
| `PAY001` | `pay001` | Payroll Officer | UK |
| `PAY002` | `pay002` | Payroll Officer | India |
| `admin` | `admin123` | Admin | US |
