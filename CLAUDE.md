# HireDesk Project CLAUDE.md

## Project Rules (never change)
- Pay and employment changes always need human approval
- Critical rules live in code, not prompts
- An agent never has more access than the person it acts for
- No secrets or personal data in code or logs
- Employees can always reach a person
- Core requirements come before Advanced ones
- Every feature has tests

## Technology Stack
- Language: Python 3.11+
- Workflow and agents: LangGraph with SQLite checkpointer
- Models: Google Gemini (gemini-3.5-flash-lite via GEMINI_API_KEY) — real LLM calls
- Database: SQLite (dev) / Postgres (prod) with SQLAlchemy
- Tools: Custom MCP server (FastAPI-based)
- Screens: React + Vite (11 tabs: Dashboard, Tickets, Chat, Employee, Project, Assigned, Task, Date, Status, Agent Activity, Search)
- Primary interface: AI Chatbot with 18 LLM-classified intents
- Auth: Password-based login (salted SHA-256) with signup, role from DB
- Agents: 9 total (1 LLM orchestrator + 8 specialized subagents, 5 use Gemini LLM)
- Routing: Country-based + workload-balanced approval assignment (manager/payroll/HR)
- Employees: 13 seeded across US, UK, India with per-region HR and payroll officers
- Coding assistant: Claude Code with named owner

## Model Routing
- gemini-3.5-flash-lite: primary model for all work (intent classification, triage, policy, resolution, synthesis, validation)
- All intent classification done by Gemini LLM — no rule-based keyword matching

## Directories
- `backend/` - All Python backend code
  - `backend/src/` - Python source code (agents, workflow, bot, database, etc.)
  - `backend/mcp/` - Model Context Protocol server tools (FastAPI app)
  - `backend/tests/` - Test cases and benchmarks
  - `backend/seed_db.py` - Database seeder with sample data
  - `backend/requirements.txt` - Python dependencies
  - `backend/Dockerfile` - Backend container image
- `frontend/` - React + Vite frontend UI
  - `frontend/src/` - React components and pages
  - `frontend/Dockerfile` - Frontend container image (nginx)
- `docs/` - Design documents and requirements
- `start.py` - One-command startup (backend + frontend)
- `docker-compose.yml` - Container orchestration

## Security Rules
- No personal data in code, prompts, or logs (mask before logging)
- Critical rules enforced in code, not model outputs
- Least-privilege access for all tools
- Every agent action is logged with case ID, user ID, action, result
- Employees can always reach a person override

## Workflow Rules
- Deterministic workflow controls order, conditions and blocked steps
- Agents exchange structured messages: task, case ID, result, status, errors
- Scratchpad for long tasks with clear expiry rules
- State saved outside model with defined stages
- Unique case/run IDs follow every agent/tool call/approval
- PreToolUse hook: check permission, inputs, approval before tool runs
- PostToolUse hook: check, clean and record tool results