"""Generate HireDesk detailed PDF document."""
import os
from fpdf import FPDF

def _ascii(text):
    """Replace unicode chars that latin-1 can't handle."""
    return (text
        .replace("\u2014", "-")   # em dash
        .replace("\u2013", "-")   # en dash
        .replace("\u2018", "'")   # left single quote
        .replace("\u2019", "'")   # right single quote
        .replace("\u201c", '"')   # left double quote
        .replace("\u201d", '"')   # right double quote
        .replace("\u2022", "-")   # bullet
        .replace("\u2026", "...")  # ellipsis
        .replace("\u2192", "->")  # arrow
        .replace("\u2260", "!=")  # not equal
    )

OUT = os.path.join(os.path.dirname(__file__), "HireDesk_Detailed_Document.pdf")


class PDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(120, 120, 120)
            self.cell(0, 8, "HireDesk - AI-Powered HR Management System", align="L")
            self.cell(0, 8, f"Page {self.page_no()}", align="R", new_x="LMARGIN", new_y="NEXT")
            self.line(10, 14, 200, 14)
            self.ln(4)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, "Jyothish Boyina | Perficient | December 2026", align="C")

    def section(self, title, level=1):
        sizes = {1: 18, 2: 14, 3: 12}
        self.set_font("Helvetica", "B", sizes.get(level, 12))
        self.set_text_color(0, 80, 160)
        self.ln(4 if level > 1 else 8)
        self.cell(0, 8, _ascii(title), new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(0, 80, 160)
        if level == 1:
            self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)

    def body(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 5.5, _ascii(text))
        self.ln(2)

    def bullet(self, items):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(30, 30, 30)
        for item in items:
            self.set_x(10)
            self.multi_cell(190, 5.5, "  - " + _ascii(item))
        self.ln(2)

    def table(self, headers, rows, col_widths=None):
        if col_widths is None:
            col_widths = [190 / len(headers)] * len(headers)
        self.set_font("Helvetica", "B", 9)
        self.set_fill_color(0, 80, 160)
        self.set_text_color(255, 255, 255)
        for i, h in enumerate(headers):
            self.cell(col_widths[i], 7, _ascii(h), border=1, fill=True, align="C")
        self.ln()
        self.set_font("Helvetica", "", 9)
        self.set_text_color(30, 30, 30)
        fill = False
        for row in rows:
            if fill:
                self.set_fill_color(240, 245, 255)
            else:
                self.set_fill_color(255, 255, 255)
            max_h = 7
            for i, cell in enumerate(row):
                self.cell(col_widths[i], max_h, _ascii(str(cell)[:60]), border=1, fill=True)
            self.ln()
            fill = not fill
        self.ln(3)


pdf = PDF()
pdf.set_auto_page_break(auto=True, margin=20)
pdf.add_page()

# ── Title Page ──
pdf.ln(40)
pdf.set_font("Helvetica", "B", 36)
pdf.set_text_color(0, 80, 160)
pdf.cell(0, 15, "HireDesk", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "", 18)
pdf.set_text_color(60, 60, 60)
pdf.cell(0, 10, "AI-Powered HR Management System", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.ln(10)
pdf.set_font("Helvetica", "", 12)
pdf.cell(0, 7, "9 Agents (5 LLM + 4 Rule-Based)  |  7 Gemini Integration Points  |  18 Intents", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.cell(0, 7, "LLM Orchestrator with Guardrails  |  MCP Tools  |  React + FastAPI  |  Full Governance", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.ln(30)
pdf.set_font("Helvetica", "I", 12)
pdf.cell(0, 7, "Jyothish Boyina  |  Perficient  |  December 2026", align="C", new_x="LMARGIN", new_y="NEXT")

# ── Table of Contents ──
pdf.add_page()
pdf.section("Table of Contents")
toc = [
    "1. Project Overview & Story",
    "2. Technology Stack",
    "3. System Architecture",
    "4. User Flow",
    "5. The 9 Agents — Roles & Responsibilities",
    "6. Gemini LLM — 7 Integration Points",
    "7. 18 Intents, Handlers & Tools",
    "8. MCP Server & Tool Endpoints",
    "9. Security Hooks (PreToolUse / PostToolUse)",
    "10. Caching Strategy (6 Cached Layers)",
    "11. State Management (6 Layers)",
    "12. Why LangGraph, Not LangChain",
    "13. Token & Cost Optimization",
    "14. Agent Communication & Context Preservation",
    "15. Governance & Security Mechanisms",
    "16. End-to-End Flow Example",
]
pdf.bullet(toc)

# ── 1. Project Overview ──
pdf.add_page()
pdf.section("1. Project Overview & Story")
pdf.body(
    "HireDesk is an AI-powered HR management system designed to automate the processing of "
    "employee HR requests. Built for an organization of 8,000 employees across US, UK, and India, "
    "it handles leave requests, salary inquiries, policy questions, onboarding, offboarding, access "
    "management, and workplace concerns."
)
pdf.section("Problem", 2)
pdf.bullet([
    "HR teams handle thousands of repetitive requests manually",
    "Ticket processing is slow, inconsistent, and error-prone",
    "Employees wait days for answers that should take seconds",
    "No consistent policy enforcement across regions",
])
pdf.section("Solution", 2)
pdf.bullet([
    "9 specialized AI agents handle different HR domains automatically",
    "Google Gemini LLM understands natural language — no forms needed",
    "Critical decisions (pay, employment) always require human approval",
    "Every action is logged, auditable, and policy-compliant",
    "Employees can always reach a human — AI assists, never replaces",
])

# ── 2. Tech Stack ──
pdf.section("2. Technology Stack")
pdf.table(
    ["Layer", "Technology", "Purpose"],
    [
        ["Backend", "Python 3.11+", "Core application language"],
        ["Workflow", "LangGraph + SQLite Checkpointer", "Agent orchestration with state persistence"],
        ["LLM", "Google Gemini 3.5 Flash Lite", "Intent classification, synthesis, responses"],
        ["Database", "SQLite (dev) / Postgres (prod)", "Ticket, employee, policy storage via SQLAlchemy"],
        ["MCP Server", "FastAPI", "Tool endpoints for agents and UI"],
        ["Frontend", "React + Vite", "5 screens: Dashboard, Tickets, Chat, Agents, Telemetry"],
        ["Interface", "AI Chatbot", "Primary user interaction with 18 classified intents"],
        ["Coding", "Claude Code", "Development assistant with named owner"],
    ],
    [30, 55, 105],
)

# ── 3. Architecture ──
pdf.section("3. System Architecture")
pdf.body(
    "The system follows a layered architecture with clear separation of concerns:"
)
pdf.section("Layer 1: User Interface", 3)
pdf.body("React + Vite frontend with 11 tabs. The ChatBot component is the primary interface where "
         "employees type natural language messages. Password-based login with signup, role determined from DB.")
pdf.section("Layer 2: MCP Server (API)", 3)
pdf.body("FastAPI-based Model Context Protocol server. Handles authentication (token-based sessions), "
         "exposes tool endpoints (policy search, leave balance, ticket CRUD, workflow triggers), "
         "and routes chatbot messages to the bot module.")
pdf.section("Layer 3: Chat Bot (Intent Router)", 3)
pdf.body("The bot module (src/bot.py) receives user messages, sanitizes input, classifies intent using "
         "Gemini LLM (1 of 18 intents), and dispatches to the appropriate handler function. Simple queries "
         "(leave balance, payroll) are handled directly. Complex requests trigger the full workflow.")
pdf.section("Layer 4: LangGraph Workflow (Agent Pipeline)", 3)
pdf.body("The core 9-agent pipeline: intake -> triage -> employee_info -> route (LLM) -> execute_subagents -> "
         "validate -> synthesize -> approve -> close. Each node is a Python function that reads/writes "
         "to the shared TicketState. State is checkpointed to SQLite after every step. The route node now "
         "uses Gemini to reason about which agents to dispatch and whether approval is needed.")
pdf.section("Layer 5: Specialized Agents", 3)
pdf.body("9 agents total: 5 LLM-powered (orchestrator, triage, policy, HR resolution, quality validation) "
         "and 4 rule-based (employee info, payroll, project mgmt, analytics). Each subagent is wrapped by "
         "PreToolUse (permission check) and PostToolUse (PII sanitization) hooks.")
pdf.section("Layer 6: Cross-Cutting Concerns", 3)
pdf.body("Cache (in-memory TTL), Scratchpad (per-case agent notes), Audit Log (every action), "
         "Token Budget (per-ticket + daily limits), Governance (backup approvers, challenges, alerts), "
         "and Operations (input sanitization, duplicate detection, idempotency, notifications).")

# ── 4. User Flow ──
pdf.add_page()
pdf.section("4. User Flow")
pdf.body("From employee message to resolution, the flow is:")
pdf.bullet([
    "1. Employee logs in with ID + password, types a message in the chatbot (React UI)",
    "2. Message hits /mcp/bot/chat API endpoint (FastAPI MCP server)",
    "3. Bot sanitizes input — injection detection, PII masking",
    "4. Gemini LLM classifies intent into 1 of 18 intents with confidence score",
    "5. Intent handler is selected from INTENT_HANDLERS registry",
    "6. Simple queries (leave balance, payroll, policy) -> direct DB lookup + LLM response",
    "7. create_ticket -> ticket created in DB -> full LangGraph workflow triggered",
    "8. Workflow: intake -> triage -> employee_info -> route -> subagents -> validate -> synthesize -> close",
    "9. Each subagent wrapped by PreToolUse and PostToolUse hooks",
    "10. Final response written by Gemini (no internal agent names exposed)",
    "11. Response saved to ticket.response, notification sent to employee",
    "12. If approval needed -> ticket status = pending -> HR notified -> human decides",
    "13. Employee can check status, challenge outcome, or escalate to human at any time",
])

# ── 5. The 9 Agents ──
pdf.add_page()
pdf.section("5. The 9 Agents — Roles & Responsibilities")
agents = [
    ["AG-001: Ticket Orchestrator", "ticket_orchestrator.py", "Yes (Gemini)", "LLM-powered routing agent. "
     "Gemini analyzes ticket content and decides which agents to dispatch, whether approval is needed, "
     "and whether the ticket spans multiple HR areas. Deterministic guardrails enforce: pay/employment "
     "always needs approval, quality validation always runs, approver resolved by country+workload. "
     "Falls back to rule-based category mapping if LLM fails. Routing rationale logged for observability."],
    ["AG-003: Ticket Triage", "ticket_triage.py", "Yes (Gemini)", "Classifies ticket category, priority, and multi-area "
     "flag. Sends ticket text to Gemini for JSON classification. Rule-based fallback using keyword matching "
     "if LLM fails. Results cached for 30 minutes."],
    ["AG-004: Policy Knowledge", "policy_knowledge.py", "Yes (Gemini)", "Retrieves matching HR policies from the "
     "database using keyword search with relevance scoring. Sends matched policies to Gemini to synthesize "
     "a cited answer. Caches results for 1 hour."],
    ["AG-005: Employee Info", "employee_info.py", "No", "Checks employee record completeness against 6 required "
     "fields: name, department, manager_id, country, role, joining_date. Reports which fields are complete "
     "and which are missing. Pure database lookup."],
    ["AG-006: HR Resolution", "hr_resolution.py", "Yes (Gemini)", "Processes leave requests (checks balance), "
     "flags approval-required categories in code (not LLM), generates resolution responses via Gemini. "
     "Leave balance check and approval gating are enforced in Python code. Cached 15 minutes."],
    ["AG-007: Payroll Support", "payroll_support.py", "No", "Looks up salary/payroll data with strict own-data-only "
     "access control. If caller != ticket owner -> blocked. High/urgent salary requests flagged for approval. "
     "No LLM — pure database + rules."],
    ["AG-008: Quality Validation", "quality_validation.py", "Yes (Gemini)", "Validates all agent outputs. "
     "Rule-based checks: failed agents, missing approvals, self-approval, cross-employee data leaks. "
     "Gemini writes a brief validation summary. Verdict: valid, incomplete, or not_permitted. Cached 15 min."],
    ["AG-009: Project Management", "project_management.py", "No", "Reports on projects linked to a ticket. "
     "Fetches milestones and tasks for each linked project. Reports progress (done/total milestones). "
     "No LLM — structured data only."],
    ["AG-010: Analytics", "analytics.py", "No", "Aggregate statistics: tickets by status/category/priority, "
     "overdue count, average resolution time, closed count. SQL aggregations. No LLM."],
]
for a in agents:
    pdf.section(a[0], 3)
    pdf.body(f"File: src/agents/{a[1]}  |  Uses LLM: {a[2]}")
    pdf.body(a[3])

# ── 6. LLM Integration ──
pdf.add_page()
pdf.section("6. Gemini LLM — 7 Integration Points")
pdf.body(
    "All LLM calls go through src/llm.py which provides call_gemini() and call_gemini_json(). "
    "This shared module handles model routing, token tracking, cost estimation, latency measurement, "
    "error handling, and audit logging for every call."
)
pdf.table(
    ["#", "Component", "Function", "Purpose", "Cache TTL"],
    [
        ["1", "Bot Intent", "call_gemini_json()", "Classify message into 1 of 18 intents", "30 min"],
        ["2", "Ticket Triage", "call_gemini_json()", "Classify category/priority/multi-area", "30 min"],
        ["3", "Orchestrator", "call_gemini_json()", "Analyze content, pick agents, decide approval", "By ticket"],
        ["4", "Policy Knowledge", "call_gemini()", "Synthesize cited policy answer", "1 hour"],
        ["5", "HR Resolution", "call_gemini()", "Write resolution response text", "15 min"],
        ["6", "Quality Validation", "call_gemini()", "Write validation summary", "15 min"],
        ["7", "Synthesize", "call_gemini()", "Write final user-facing response", "15 min"],
    ],
    [8, 32, 38, 68, 20],
)
pdf.body(
    "KEY DESIGN PRINCIPLE: Critical rules (approval requirements, access control, self-approval blocks, "
    "data isolation) are enforced in Python code as guardrails, never by the LLM alone. The orchestrator's "
    "LLM decides routing, but guardrails enforce: pay/employment always needs approval, quality validation "
    "always runs, approver resolved by country+workload. If Gemini fails, every agent has a rule-based "
    "fallback that produces a correct (if less natural) result."
)

# ── 7. Intents, Handlers & Tools ──
pdf.section("7. 18 Intents, Handlers & Tools")
pdf.body(
    "Intent is WHAT the user wants (a label from classification). "
    "Handler is the FUNCTION that processes that intent. "
    "Tool is HOW the handler gets work done (DB queries, LLM calls, API endpoints)."
)
pdf.body(
    "Intent -> Handler -> Tool. One intent can trigger many tools across many agents. "
    "Classification does not equal authorization — the handler checks permissions in code."
)
pdf.table(
    ["#", "Intent", "Handler", "Access"],
    [
        ["1", "greeting", "_handle_greeting", "Everyone"],
        ["2", "create_ticket", "_handle_create_ticket", "Everyone"],
        ["3", "check_status", "_handle_check_status", "Everyone"],
        ["4", "list_tickets", "_handle_list_tickets", "Everyone"],
        ["5", "approve_ticket", "_handle_approve", "HR/Manager/Admin"],
        ["6", "reject_ticket", "_handle_reject", "HR/Manager/Admin"],
        ["7", "send_back_ticket", "_handle_send_back", "HR/Manager/Admin"],
        ["8", "challenge_ticket", "_handle_challenge", "Everyone (own)"],
        ["9", "close_ticket", "_handle_close_ticket", "HR/Manager/Admin"],
        ["10", "reopen_ticket", "_handle_reopen_ticket", "Everyone (own)"],
        ["11", "escalate_ticket", "_handle_escalate_ticket", "Everyone"],
        ["12", "reassign_ticket", "_handle_reassign", "HR/Manager/Admin"],
        ["13", "agent_activity", "_handle_agent_activity", "Everyone/Admin"],
        ["14", "policy_question", "_handle_policy_question", "Everyone"],
        ["15", "leave_balance", "_handle_leave_balance", "Everyone"],
        ["16", "payroll_info", "_handle_payroll_info", "Everyone"],
        ["17", "escalate_human", "_handle_escalate", "Everyone"],
        ["18", "general_question", "_handle_general", "Everyone"],
    ],
    [10, 40, 55, 50],
)

# ── 8. MCP Server ──
pdf.add_page()
pdf.section("8. MCP Server & Tool Endpoints")
pdf.body(
    "The MCP (Model Context Protocol) server is a FastAPI application (mcp/server.py) that exposes "
    "all HR data and operations as RESTful tool endpoints. It serves both the React UI and the internal "
    "agent system."
)
pdf.section("Authentication", 2)
pdf.body("Token-based sessions: /mcp/signin returns a UUID token. All subsequent requests require "
         "X-MCP-Token header. Roles: employee, manager, hr_officer, payroll_officer, admin.")
pdf.section("Tool Endpoints", 2)
pdf.table(
    ["Category", "Endpoint", "Purpose"],
    [
        ["Auth", "/mcp/signin", "Login with employee_id + role, get token"],
        ["Auth", "/mcp/signout", "End session"],
        ["Data", "/mcp/tools/policy_search", "Search policies by keyword/category/country"],
        ["Data", "/mcp/tools/leave_balance", "Check leave balance (own-data-only)"],
        ["Data", "/mcp/tools/search", "Full-text search across tickets"],
        ["Workflow", "/mcp/case/create", "Create a new ticket"],
        ["Workflow", "/mcp/case/update", "Approve/reject/send back/close"],
        ["Workflow", "/mcp/workflow/run", "Trigger full 9-agent pipeline"],
        ["Workflow", "/mcp/workflow/dry_run", "Simulate without changing data"],
        ["Bot", "/mcp/bot/chat", "Main chatbot endpoint"],
        ["Bot", "/mcp/bot/suggestions", "Context-aware quick actions"],
        ["Telemetry", "/mcp/telemetry/cache_stats", "Cache hit rates by agent"],
        ["Telemetry", "/mcp/agents/register", "Registered agent metadata"],
    ],
    [25, 55, 105],
)

# ── 9. Hooks ──
pdf.section("9. Security Hooks (PreToolUse / PostToolUse)")
pdf.body("Every subagent execution in execute_subagents_node is wrapped by two hooks defined in "
         "src/hooks.py. These enforce security at the tool execution boundary.")
pdf.section("PreToolUse (Before Agent Runs)", 2)
pdf.bullet([
    "Role-based permission: ROLE_TOOL_ACCESS map checks if caller's role can use this agent",
    "Cross-employee data block: only HR/payroll/admin can access other employees' payroll",
    "Approval gate: salary + leaving + workplace_concern categories flagged as requiring approval",
    "Input validation: truncate inputs >5000 chars, block SQL injection patterns (DROP, UNION SELECT, OR 1=1)",
])
pdf.section("PostToolUse (After Agent Runs)", 2)
pdf.bullet([
    "Completeness check: every result must contain agent, case_id, status fields",
    "Cross-employee data leak detection: if payroll returns wrong employee's data, flagged",
    "Anomaly detection: results >50KB flagged as suspicious",
    "PII sanitization: salary, SSN, bank account, email, phone, name fields masked in audit logs",
])

# ── 10. Caching ──
pdf.add_page()
pdf.section("10. Caching Strategy (6 Cached Layers)")
pdf.body("HireDesk uses an in-memory TTL cache (src/cache.py) with SHA-256 hashed keys, "
         "auto-eviction on access, hit/miss/eviction stats, and sensitive-data blocking.")
pdf.table(
    ["Component", "TTL", "Cache Key", "Why"],
    [
        ["Bot Intent", "30 min", "message + role", "Same question = same intent"],
        ["Ticket Triage", "30 min", "category + subject + desc", "Similar tickets = same class"],
        ["Policy Knowledge", "1 hour", "query + country + category", "Policies rarely change"],
        ["HR Resolution", "15 min", "category + subject + balance", "Balance in key detects changes"],
        ["Quality Validation", "15 min", "verdict + issues + statuses", "Same results = same validation"],
        ["Synthesize", "15 min", "category + subject + ctx hash", "Same outputs = same response"],
    ],
    [32, 15, 60, 55],
)
pdf.section("Never Cached", 2)
pdf.body("payroll_support and employee_info are in the NEVER_CACHE set. Any cache_get/cache_set "
         "call for these agents returns None/False immediately. A 'blocked_sensitive' counter tracks "
         "how many cache attempts were blocked.")

# ── 11. State Management ──
pdf.section("11. State Management (6 Layers)")
pdf.table(
    ["Layer", "Scope", "Storage", "Survives Restart?"],
    [
        ["TicketState", "Per workflow run", "LangGraph in-memory", "No (checkpointed)"],
        ["SQLite Checkpoint", "Per workflow step", "data/checkpoints.sqlite", "Yes"],
        ["Scratchpad", "Per case, 72hr TTL", "CaseState DB table", "Yes"],
        ["Database (Ticket)", "Permanent lifecycle", "SQLite/Postgres", "Yes"],
        ["In-Memory Runtime", "Per server session", "Python dicts/lists", "No"],
        ["UI Session", "Per user session", "session_state / Context", "No"],
    ],
    [35, 35, 50, 35],
)
pdf.body(
    "TicketState is the per-run workflow state with 20+ fields flowing through all 9 agents. "
    "The database ticket record is the persistent lifecycle state (open -> pending -> closed). "
    "The scratchpad is shared agent memory within a case. Cache, budget, and queues are runtime "
    "optimizations that reset on restart."
)

# ── 12. LangGraph vs LangChain ──
pdf.add_page()
pdf.section("12. Why LangGraph, Not LangChain")
pdf.body("Both are from LangChain Inc., but solve different problems.")
pdf.section("LangChain: Chains (Linear)", 2)
pdf.body("Best for: linear LLM chains, RAG pipelines, simple tool-calling agents, prompt templates. "
         "A SequentialChain runs the same steps in the same order every time. It passes the output "
         "of one step as the input to the next.")
pdf.section("LangGraph: Graphs (Stateful, Branching)", 2)
pdf.body("Best for: multi-agent workflows with shared mutable state, conditional branching, "
         "checkpointing, dynamic agent dispatch, and graph visualization.")
pdf.section("Why HireDesk Needs LangGraph", 2)
pdf.bullet([
    "Shared mutable state: 20+ fields in TicketState read/written by all 9 agents. LangGraph manages "
    "this automatically; LangChain only passes outputs forward.",
    "Conditional routing: synthesize -> approve (if needed) -> close. One line in LangGraph "
    "(add_conditional_edges). Nested if/else in LangChain.",
    "Checkpointing: SQLite saver built in. Crash at step 7? Resume from 7. LangChain has no "
    "built-in checkpointing.",
    "Dynamic dispatch: orchestrator picks different agents per ticket category at runtime. "
    "LangChain chains are fixed sequences.",
    "Graph visualization: compiled_workflow.get_graph() renders the flow. LangChain provides no "
    "equivalent for complex workflows.",
])

# ── 13. Token & Cost ──
pdf.section("13. Token & Cost Optimization")
pdf.body("6 techniques to minimize LLM spending while maintaining quality:")
pdf.bullet([
    "1. Response Caching (6 layers): Skip LLM entirely for repeated/similar inputs. 15min-1hr TTLs.",
    "2. Model Routing: All calls route to gemini-3.5-flash-lite, the cheapest tier ($0.075/M input).",
    "3. Max Output Token Limits: Each call caps output — intent: 256, validation: 200, resolution: 300, "
    "synthesis: 512 tokens.",
    "4. Per-Ticket Token Budget: Hard limit of 2,000 tokens per ticket. Alert triggered if exceeded.",
    "5. Daily Token Budget: 100,000 tokens/day global cap. Tracked and logged.",
    "6. Rule-Based Fallbacks: Every LLM call has a fallback. If Gemini fails, keyword matching, DB "
    "lookups, and template responses produce correct results at zero token cost.",
])

# ── 14. Agent Communication ──
pdf.section("14. Agent Communication & Context Preservation")
pdf.section("Structured Message Protocol", 2)
pdf.body("Every agent returns the same structure: {agent, case_id, status, result, error}. "
         "This ensures any agent can read any other agent's output, quality validation can check "
         "all results, and synthesize can combine all findings.")
pdf.section("Context Through State", 2)
pdf.body("TicketState.agent_results is a dict where each agent ADDS its results. No agent overwrites "
         "another's output. The synthesize node reads ALL results at the end. The history list tracks "
         "every step with timestamps.")
pdf.section("Supporting Mechanisms", 2)
pdf.bullet([
    "Scratchpad: agents write per-case notes, 72hr TTL, PII-masked, stored in CaseState table",
    "Unique IDs: case_id (HRT-YYYYMMDD-XXXXXX) + run_id (UUID) follow every call",
    "Audit Log: case_id + run_id + step + actor + action + details + timestamp for every operation",
    "Checkpointing: state persisted after every node — no context lost on failure",
])

# ── 15. Governance ──
pdf.add_page()
pdf.section("15. Governance & Security Mechanisms")
pdf.table(
    ["Code", "Mechanism", "Description"],
    [
        ["AR1", "Self-Approval Block", "Employee cannot approve own ticket, enforced in code"],
        ["AR2", "Backup Approver", "No action in 4 hours -> auto-escalate to backup"],
        ["AR3", "Challenge Mechanism", "Employee disputes outcome -> human reviewer assigned"],
        ["AR6", "Dry-Run Mode", "Simulate full workflow without changing records"],
        ["AR8", "Agent Register", "Every agent registered: ID, owner, version, tools, LLM, status"],
        ["MT5", "Token Budget", "Per-ticket (2,000) and daily (100,000) limits with alerts"],
        ["OB6", "Failure Alerts", "Consecutive failures, cost spikes, budget exceeded -> alert"],
        ["SP1", "Input Sanitization", "Prompt injection, SQL injection, XSS detection"],
        ["SP5", "PII Masking", "SSN, credit card, email patterns masked before logging"],
        ["CS13", "PreToolUse Hook", "Permission + input validation before every agent"],
        ["CS14", "PostToolUse Hook", "Completeness + PII mask + anomaly detection after every agent"],
    ],
    [15, 40, 120],
)
pdf.body("Security principles: No PII in code, prompts, or logs. Critical rules enforced in code, "
         "not model outputs. Least-privilege access for all tools. Every agent action logged with "
         "case_id, user_id, action, result. Employees can always reach a person.")

# ── 16. E2E Flow ──
pdf.section("16. End-to-End Flow — Leave Request Example")
pdf.body('Employee types: "I want to take leave next week"')
pdf.bullet([
    "Step 1: ChatBot receives message via /mcp/bot/chat",
    "Step 2: Input sanitized (injection check, PII mask)",
    "Step 3: Gemini classifies intent -> create_ticket (category: leave, confidence: 0.95)",
    "Step 4: Duplicate check -> no match found",
    "Step 5: Ticket HRT-20261230-A1B2C3 created in SQLite",
    "Step 6: LangGraph workflow starts with TicketState",
    "Step 7: INTAKE - sanitize, duplicate check, set SLA due date",
    "Step 8: TRIAGE (Gemini) - confirms leave/low priority",
    "Step 9: EMPLOYEE INFO - profile verified (6/6 fields complete)",
    "Step 10: ORCHESTRATOR (Gemini) - analyzes content, picks [policy_knowledge, hr_resolution], "
    "decides no approval needed. Guardrails confirm. Rationale logged.",
    "Step 11: PreToolUse hook - permission check: PASS for both agents",
    "Step 12: POLICY KNOWLEDGE (Gemini) - 'Annual leave requires 5 days advance notice'",
    "Step 13: HR RESOLUTION (Gemini) - balance: 15 days left, writes response",
    "Step 14: PostToolUse hook - PII masked, no data leaks detected",
    "Step 15: Scratchpad updated with both agent summaries",
    "Step 16: QUALITY VALIDATION (Gemini) - verdict: valid, 0 issues",
    "Step 17: SYNTHESIZE (Gemini) - writes clean user-facing response",
    "Step 18: CLOSE - status: needs_review, response saved, notification sent",
    "Step 19: Response displayed in chatbot to employee",
])
pdf.body(
    'Final response: "Your leave request has been reviewed. Annual leave requires 5 days advance '
    'notice. You have 15 days remaining. Your request has been submitted for HR review. '
    'You will be notified of the decision."'
)

pdf.output(OUT)
print(f"PDF saved: {OUT}")
