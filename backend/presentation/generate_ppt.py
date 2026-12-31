"""Generate HireDesk presentation PPT."""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os

OUT = os.path.join(os.path.dirname(__file__), "HireDesk_Presentation_v2.pptx")

# Color palette
BG_DARK   = RGBColor(0x1A, 0x1A, 0x2E)
BG_MID    = RGBColor(0x16, 0x21, 0x3E)
ACCENT    = RGBColor(0x00, 0xD2, 0xFF)
ACCENT2   = RGBColor(0x7B, 0x2F, 0xF7)
WHITE     = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT     = RGBColor(0xCC, 0xCC, 0xCC)
GREEN     = RGBColor(0x00, 0xE6, 0x76)
ORANGE    = RGBColor(0xFF, 0xA5, 0x00)
RED       = RGBColor(0xFF, 0x45, 0x45)
YELLOW    = RGBColor(0xFF, 0xD7, 0x00)

prs = Presentation()
prs.slide_width  = Inches(13.333)
prs.slide_height = Inches(7.5)
W = prs.slide_width
H = prs.slide_height


def _bg(slide, color=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _rect(slide, left, top, w, h, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def _text_box(slide, left, top, w, h, text, size=18, color=WHITE, bold=False, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(left, top, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.alignment = align
    return tb


def _bullet_slide(slide, left, top, w, h, items, size=16, color=WHITE, spacing=Pt(6)):
    tb = slide.shapes.add_textbox(left, top, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = item
        p.font.size = Pt(size)
        p.font.color.rgb = color
        p.space_after = spacing
    return tb


def _title_bar(slide, title, subtitle=""):
    _rect(slide, 0, 0, W, Inches(1.3), BG_MID)
    _rect(slide, 0, Inches(1.28), W, Pt(3), ACCENT)
    _text_box(slide, Inches(0.6), Inches(0.2), Inches(10), Inches(0.6), title, size=30, color=ACCENT, bold=True)
    if subtitle:
        _text_box(slide, Inches(0.6), Inches(0.75), Inches(10), Inches(0.5), subtitle, size=16, color=LIGHT)


def _card(slide, left, top, w, h, title, body, title_color=ACCENT, body_color=LIGHT):
    _rect(slide, left, top, w, h, RGBColor(0x20, 0x28, 0x45))
    _text_box(slide, left + Pt(10), top + Pt(6), w - Pt(20), Pt(24), title, size=14, color=title_color, bold=True)
    _bullet_slide(slide, left + Pt(10), top + Pt(32), w - Pt(20), h - Pt(40), body, size=11, color=body_color, spacing=Pt(3))


# ============================================================
# SLIDE 1 — Title
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_rect(sl, 0, 0, W, H, BG_DARK)
_rect(sl, 0, Inches(3.0), W, Pt(3), ACCENT)
_text_box(sl, Inches(1), Inches(1.5), Inches(11), Inches(1.2), "HireDesk", size=54, color=ACCENT, bold=True, align=PP_ALIGN.CENTER)
_text_box(sl, Inches(1), Inches(2.5), Inches(11), Inches(0.6), "AI-Powered HR Management System", size=28, color=WHITE, align=PP_ALIGN.CENTER)
_text_box(sl, Inches(1), Inches(3.5), Inches(11), Inches(1.5),
    "9-Agent Agentic Workflow  |  18 LLM-Classified Intents  |  LangGraph Orchestration\n"
    "Gemini Flash LLM  |  MCP Tools  |  React + FastAPI  |  Full Governance",
    size=16, color=LIGHT, align=PP_ALIGN.CENTER)
_text_box(sl, Inches(1), Inches(5.5), Inches(11), Inches(0.5), "Jyothish Boyina  |  December 2026", size=16, color=LIGHT, align=PP_ALIGN.CENTER)


# ============================================================
# SLIDE 2 — The Story
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "The Story — Why HireDesk?", "Problem → Solution → Impact")
items = [
    "PROBLEM: HR teams handle 1000s of repetitive requests — leave, salary, policy, onboarding",
    "Manual ticket processing is slow, inconsistent, and error-prone",
    "Employees wait days for answers that should take seconds",
    "",
    "SOLUTION: An AI-powered agentic system where:",
    "   • 9 specialized agents handle different HR domains automatically",
    "   • Gemini LLM understands natural language — no forms needed",
    "   • Critical decisions (pay, employment) always require human approval",
    "   • Every action is logged, auditable, and policy-compliant",
    "",
    "IMPACT:",
    "   • Instant responses for policy, leave balance, payroll queries",
    "   • Automated triage, routing, and resolution for 8 ticket categories",
    "   • Employees can always reach a human — AI assists, never replaces",
]
_bullet_slide(sl, Inches(0.6), Inches(1.6), Inches(12), Inches(5.5), items, size=16, color=WHITE)


# ============================================================
# SLIDE 3 — Tech Stack
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "Technology Stack")

cols = [
    ("Backend", ["Python 3.11+", "LangGraph (workflow engine)", "SQLAlchemy ORM", "SQLite (dev) / Postgres (prod)", "FastAPI (MCP server)"], Inches(0.4)),
    ("AI / LLM", ["Google Gemini 3.5 Flash Lite", "6 LLM integration points", "Intent classification (JSON)", "Policy synthesis", "Response generation"], Inches(3.3)),
    ("Frontend", ["React + Vite", "5 screens (Dashboard, Tickets,", "  Chat, Agents, Telemetry)", "Real-time chatbot interface", "Markdown rendering"], Inches(6.2)),
    ("Infrastructure", ["MCP protocol (FastAPI)", "SQLite checkpointing", "In-memory response cache", "Audit logging (every action)", "Token budget enforcement"], Inches(9.1)),
]
for title, items, left in cols:
    _card(sl, left, Inches(1.6), Inches(2.7), Inches(3.2), title, items)


# ============================================================
# SLIDE 4 — Architecture Overview (Visual Boxes)
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "System Architecture", "End-to-end flow from user to response")

# --- Helper: rounded-ish box with label ---
def _arch_box(slide, left, top, w, h, label, sublabel="", border_color=ACCENT, bg=RGBColor(0x1E, 0x25, 0x42)):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1.5)
    tf = shape.text_frame
    tf.word_wrap = True
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    p = tf.paragraphs[0]
    p.text = label
    p.font.size = Pt(11)
    p.font.color.rgb = WHITE
    p.font.bold = True
    if sublabel:
        p2 = tf.add_paragraph()
        p2.text = sublabel
        p2.font.size = Pt(9)
        p2.font.color.rgb = LIGHT
        p2.alignment = PP_ALIGN.CENTER

def _arch_arrow(slide, x1, y1, x2, y2, color=ACCENT):
    connector = slide.shapes.add_connector(1, x1, y1, x2, y2)  # 1 = straight
    connector.line.color.rgb = color
    connector.line.width = Pt(1.5)

# Layer row positions
L1_Y = Inches(1.5)
L2_Y = Inches(2.45)
L3_Y = Inches(3.4)
L4_Y = Inches(4.35)
L5_Y = Inches(5.5)
ROW_H = Inches(0.7)

# ── Layer 1: User Interface ──
_rect(sl, Inches(0.3), L1_Y - Pt(2), Inches(12.7), Inches(0.85), RGBColor(0x14, 0x1A, 0x35))
_text_box(sl, Inches(0.4), L1_Y - Pt(1), Inches(1.6), Pt(14), "UI LAYER", size=8, color=ACCENT, bold=True)
_arch_box(sl, Inches(1.0), L1_Y + Pt(6), Inches(2.0), ROW_H, "React + Vite", "5 Screens", border_color=ACCENT)
_arch_box(sl, Inches(3.3), L1_Y + Pt(6), Inches(2.0), ROW_H, "ChatBot", "Primary Interface", border_color=ACCENT)
_arch_box(sl, Inches(5.6), L1_Y + Pt(6), Inches(2.0), ROW_H, "Streamlit", "Admin View", border_color=ACCENT)
# Arrows down
_arch_arrow(sl, Inches(4.3), L1_Y + Pt(6) + ROW_H, Inches(4.3), L2_Y + Pt(6))

# ── Layer 2: MCP Server ──
_rect(sl, Inches(0.3), L2_Y - Pt(2), Inches(12.7), Inches(0.85), RGBColor(0x14, 0x1A, 0x35))
_text_box(sl, Inches(0.4), L2_Y - Pt(1), Inches(1.6), Pt(14), "API LAYER", size=8, color=ACCENT2, bold=True)
_arch_box(sl, Inches(1.0), L2_Y + Pt(6), Inches(2.5), ROW_H, "FastAPI MCP Server", "Auth + Tools + Workflow", border_color=ACCENT2)
_arch_box(sl, Inches(3.8), L2_Y + Pt(6), Inches(2.5), ROW_H, "Bot (Intent Router)", "Gemini classifies 18 intents", border_color=GREEN)
_arch_box(sl, Inches(6.6), L2_Y + Pt(6), Inches(2.0), ROW_H, "Direct Handlers", "leave, payroll, policy", border_color=LIGHT)
_arch_box(sl, Inches(8.9), L2_Y + Pt(6), Inches(2.0), ROW_H, "Workflow Trigger", "create_ticket intent", border_color=ORANGE)
_arch_arrow(sl, Inches(9.9), L2_Y + Pt(6) + ROW_H, Inches(6.5), L3_Y + Pt(6))

# ── Layer 3: LangGraph Pipeline ──
_rect(sl, Inches(0.3), L3_Y - Pt(2), Inches(12.7), Inches(0.85), RGBColor(0x14, 0x1A, 0x35))
_text_box(sl, Inches(0.4), L3_Y - Pt(1), Inches(1.8), Pt(14), "WORKFLOW", size=8, color=ORANGE, bold=True)
pipe_nodes = [
    ("Intake", LIGHT, Inches(0.8)),
    ("Triage", ACCENT, Inches(2.3)),
    ("Emp Info", LIGHT, Inches(3.8)),
    ("Route", LIGHT, Inches(5.3)),
    ("Subagents", YELLOW, Inches(6.8)),
    ("Validate", ACCENT, Inches(8.5)),
    ("Synthesize", ACCENT, Inches(10.0)),
    ("Close", LIGHT, Inches(11.5)),
]
for label, clr, left in pipe_nodes:
    _arch_box(sl, left, L3_Y + Pt(6), Inches(1.3), ROW_H, label, border_color=clr, bg=RGBColor(0x22, 0x28, 0x50))
# Arrows between pipeline nodes
for i in range(len(pipe_nodes) - 1):
    x1 = pipe_nodes[i][2] + Inches(1.3)
    x2 = pipe_nodes[i+1][2]
    mid_y = L3_Y + Pt(6) + ROW_H / 2
    _arch_arrow(sl, x1, mid_y, x2, mid_y, color=ORANGE)

# ── Layer 4: Agents ──
_rect(sl, Inches(0.3), L4_Y - Pt(2), Inches(12.7), Inches(0.95), RGBColor(0x14, 0x1A, 0x35))
_text_box(sl, Inches(0.4), L4_Y - Pt(1), Inches(1.8), Pt(14), "AGENTS", size=8, color=YELLOW, bold=True)
agent_boxes = [
    ("Policy\nKnowledge", ACCENT, Inches(0.8)),
    ("HR\nResolution", ACCENT, Inches(2.5)),
    ("Payroll\nSupport", LIGHT, Inches(4.2)),
    ("Employee\nInfo", LIGHT, Inches(5.9)),
    ("Project\nMgmt", LIGHT, Inches(7.6)),
    ("Analytics", LIGHT, Inches(9.3)),
    ("Quality\nValidation", ACCENT, Inches(11.0)),
]
for label, clr, left in agent_boxes:
    _arch_box(sl, left, L4_Y + Pt(8), Inches(1.5), Inches(0.72), label, border_color=clr, bg=RGBColor(0x22, 0x28, 0x50))

# Hook labels on sides
_text_box(sl, Inches(0.3), L4_Y + Pt(14), Inches(0.5), Inches(0.5), "Pre\nHook", size=7, color=RED, bold=True)
_text_box(sl, Inches(12.5), L4_Y + Pt(14), Inches(0.5), Inches(0.5), "Post\nHook", size=7, color=RED, bold=True)

# ── Layer 5: Cross-cutting ──
_rect(sl, Inches(0.3), L5_Y - Pt(2), Inches(12.7), Inches(0.85), RGBColor(0x14, 0x1A, 0x35))
_text_box(sl, Inches(0.4), L5_Y - Pt(1), Inches(1.8), Pt(14), "CROSS-CUTTING", size=8, color=RED, bold=True)
cross_items = [
    ("Cache", GREEN, Inches(0.8)),
    ("Scratchpad", GREEN, Inches(2.5)),
    ("Audit Log", YELLOW, Inches(4.2)),
    ("Token Budget", ORANGE, Inches(5.9)),
    ("Governance", RED, Inches(7.6)),
    ("Checkpoint", ACCENT, Inches(9.3)),
    ("Notifications", LIGHT, Inches(11.0)),
]
for label, clr, left in cross_items:
    _arch_box(sl, left, L5_Y + Pt(6), Inches(1.5), Inches(0.55), label, border_color=clr, bg=RGBColor(0x22, 0x28, 0x50))

# Legend at bottom
_text_box(sl, Inches(0.5), Inches(6.65), Inches(12), Pt(16),
    "Blue border = uses Gemini LLM    |    Gray border = rule-based    |    Yellow = dynamic dispatch    |    Red = security hooks",
    size=9, color=LIGHT)


# ============================================================
# SLIDE 5 — User Flow
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "User Flow", "From employee message to resolution")

flow = [
    "1.  Employee types a message in the chatbot (React UI or Streamlit)",
    "2.  Message hits /mcp/bot/chat API endpoint (FastAPI MCP server)",
    "3.  Bot sanitizes input (injection detection, PII masking)",
    "4.  Gemini LLM classifies intent → 1 of 18 intents with confidence score",
    "5.  Intent handler is selected from the INTENT_HANDLERS registry",
    "6.  For simple queries (leave balance, payroll, policy) → direct DB lookup + LLM response",
    "7.  For create_ticket → ticket created in DB → full LangGraph workflow triggered:",
    "       intake → triage → employee_info → route → subagents → validate → synthesize → close",
    "8.  Each subagent wrapped by PreToolUse (permission) and PostToolUse (PII mask) hooks",
    "9.  Final response written by Gemini (no agent names exposed to user)",
    "10. Response saved to ticket.response, notification sent to employee",
    "11. If approval needed → ticket status = pending → HR notified → human decides",
    "12. Employee can check status, challenge outcome, or escalate to human at any time",
]
_bullet_slide(sl, Inches(0.6), Inches(1.6), Inches(12), Inches(5.5), items=flow, size=15, color=WHITE)


# ============================================================
# SLIDE 6 — All 9 Agents
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "9 Agents — Overview", "1 Orchestrator + 8 Specialized Subagents")

agents = [
    ("AG-001: Ticket Orchestrator", ["Routes tickets to correct subagents", "Category → agent mapping (rule-based)", "Multi-area detection merges agent lists", "No LLM — pure deterministic routing"], Inches(0.3), Inches(1.6)),
    ("AG-003: Ticket Triage", ["Classifies category, priority, multi-area", "Gemini LLM with JSON output", "Rule-based fallback if LLM fails", "Cached 30 min TTL"], Inches(3.4), Inches(1.6)),
    ("AG-004: Policy Knowledge", ["Retrieves matching HR policies from DB", "Gemini synthesizes cited answer", "Keyword search + relevance scoring", "Cached 1 hour TTL"], Inches(6.5), Inches(1.6)),
    ("AG-005: Employee Info", ["Checks employee record completeness", "6 required fields verified", "Reports missing fields", "No LLM — pure database lookup"], Inches(9.6), Inches(1.6)),
    ("AG-006: HR Resolution", ["Processes leave, approval, general HR requests", "Leave balance check in code", "Approval flagging in code (not LLM)", "Gemini writes response text, cached 15m"], Inches(0.3), Inches(4.2)),
    ("AG-007: Payroll Support", ["Salary/payroll data lookup", "Strict own-data-only access", "High/urgent salary → needs approval", "No LLM — pure database + rules"], Inches(3.4), Inches(4.2)),
    ("AG-008: Quality Validation", ["Validates all agent outputs", "Self-approval, data leak detection", "Rule checks + Gemini summary", "Verdict: valid/incomplete/not_permitted"], Inches(6.5), Inches(4.2)),
    ("AG-009/010: Project Mgmt & Analytics", ["Project: linked projects, milestones, tasks", "Analytics: aggregate stats by status/cat/pri", "Both pure database lookups", "No LLM — structured data only"], Inches(9.6), Inches(4.2)),
]
for title, body, left, top in agents:
    _card(sl, left, top, Inches(2.9), Inches(2.3), title, body)


# ============================================================
# SLIDE 7 — LLM Integration Points
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "Gemini LLM — 6 Integration Points", "Where AI meets code, and where code stays in control")

llm_points = [
    ("1. Bot Intent Classification", "bot.py → call_gemini_json()", "Classifies user message into 1 of 18 intents with extracted fields", "Cached 30 min by message+role"),
    ("2. Ticket Triage", "ticket_triage.py → call_gemini_json()", "Classifies ticket category, priority, multi-area with reasoning", "Cached 30 min by category+subject+desc"),
    ("3. Policy Knowledge", "policy_knowledge.py → call_gemini()", "Synthesizes cited answer from retrieved HR policies", "Cached 1 hour by query+country+category"),
    ("4. HR Resolution", "hr_resolution.py → call_gemini()", "Writes natural-language responses for leave/approval/general HR", "Cached 15 min by category+subject+balance"),
    ("5. Quality Validation", "quality_validation.py → call_gemini()", "Writes validation summary after rule-based checks pass", "Cached 15 min by verdict+issues+agent statuses"),
    ("6. Final Synthesis", "workflow.py → call_gemini()", "Writes the clean user-facing response (no agent names)", "Cached 15 min by category+subject+context hash"),
]

y = Inches(1.6)
for title, loc, desc, cache in llm_points:
    _rect(sl, Inches(0.4), y, Inches(12.5), Inches(0.8), RGBColor(0x20, 0x28, 0x45))
    _text_box(sl, Inches(0.6), y + Pt(4), Inches(3.5), Pt(20), title, size=13, color=ACCENT, bold=True)
    _text_box(sl, Inches(4.2), y + Pt(4), Inches(2.5), Pt(20), loc, size=11, color=YELLOW)
    _text_box(sl, Inches(0.6), y + Pt(28), Inches(6), Pt(20), desc, size=11, color=WHITE)
    _text_box(sl, Inches(7.0), y + Pt(4), Inches(5.5), Pt(20), cache, size=11, color=GREEN)
    y += Inches(0.9)

_text_box(sl, Inches(0.6), y + Pt(8), Inches(12), Pt(24),
    "KEY: Critical rules (approval, access control, self-approval blocks) are enforced in CODE, not by the LLM. "
    "Gemini handles natural language — classification, synthesis, response writing. Every LLM call has a rule-based fallback.",
    size=12, color=ORANGE, bold=True)


# ============================================================
# SLIDE 8 — 18 Intents
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "18 LLM-Classified Intents", "Every user message is classified by Gemini into one of these")

col1 = [
    "1.  greeting — hello, hi, thanks",
    "2.  create_ticket — new request/complaint",
    "3.  check_status — ticket updates",
    "4.  list_tickets — show my tickets",
    "5.  approve_ticket — accept (HR only)",
    "6.  reject_ticket — deny (HR only)",
    "7.  send_back_ticket — needs info (HR only)",
    "8.  challenge_ticket — dispute/appeal",
    "9.  close_ticket — mark done (HR only)",
]
col2 = [
    "10. reopen_ticket — reopen closed ticket",
    "11. escalate_ticket — bump priority",
    "12. reassign_ticket — transfer (HR only)",
    "13. agent_activity — what agents did",
    "14. policy_question — company rules",
    "15. leave_balance — remaining days",
    "16. payroll_info — salary/payslip",
    "17. escalate_human — talk to a person",
    "18. general_question — catch-all",
]
_bullet_slide(sl, Inches(0.5), Inches(1.6), Inches(5.5), Inches(5), col1, size=14, color=WHITE)
_bullet_slide(sl, Inches(6.5), Inches(1.6), Inches(5.5), Inches(5), col2, size=14, color=WHITE)

_text_box(sl, Inches(0.5), Inches(6.2), Inches(12), Pt(24),
    "Role enforcement: Gemini always classifies correctly. If an employee says 'approve this', intent = approve_ticket. "
    "But the HANDLER checks permissions in code and returns an error. Classification ≠ Authorization.",
    size=12, color=ORANGE, bold=True)


# ============================================================
# SLIDE 9 — MCP Server & Tools
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "MCP Server & Tools", "FastAPI-based Model Context Protocol server — the tool layer")

tools = [
    ("Authentication", ["/mcp/signin — token-based session login", "/mcp/signout — end session", "Role-based: employee, manager, hr_officer, payroll_officer, admin"]),
    ("Data Tools", ["/mcp/tools/policy_search — search policies by keyword/category/country", "/mcp/tools/leave_balance — check leave (own-data-only for employees)", "/mcp/tools/search — full-text search across all tickets"]),
    ("Workflow Tools", ["/mcp/case/create — create a new ticket", "/mcp/case/update — approve/reject/send back/close", "/mcp/workflow/run — trigger full 9-agent pipeline", "/mcp/workflow/dry_run — simulate without changing data"]),
    ("Bot & Telemetry", ["/mcp/bot/chat — main chatbot endpoint (calls src.bot.chat())", "/mcp/bot/suggestions — context-aware quick actions", "/mcp/telemetry/cache_stats — cache hit rates, by-agent breakdown", "/mcp/agents/register — registered agent metadata"]),
]
y = Inches(1.6)
for title, items in tools:
    _card(sl, Inches(0.4), y, Inches(12.4), Inches(1.2), title, items, title_color=ACCENT)
    y += Inches(1.35)


# ============================================================
# SLIDE 10 — Hooks
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "Security Hooks — PreToolUse & PostToolUse", "Every subagent execution is wrapped with security checks")

_card(sl, Inches(0.4), Inches(1.6), Inches(6), Inches(4.5),
    "PreToolUse (Before Agent Runs)", [
        "1. Role-based permission check",
        "   ROLE_TOOL_ACCESS map → employee/manager/HR/admin",
        "",
        "2. Cross-employee data block",
        "   Only HR/payroll/admin can see other employees' payroll",
        "",
        "3. Approval gate",
        "   salary + leaving + workplace_concern → flagged",
        "",
        "4. Input validation",
        "   Truncate oversized inputs (>5000 chars)",
        "   Block SQL injection patterns (DROP, UNION SELECT, OR 1=1)",
    ], title_color=ACCENT)

_card(sl, Inches(6.8), Inches(1.6), Inches(6), Inches(4.5),
    "PostToolUse (After Agent Runs)", [
        "1. Completeness check",
        "   Every result must have: agent, case_id, status",
        "",
        "2. Cross-employee data leak detection",
        "   If payroll returns wrong employee's data → flagged",
        "",
        "3. Anomaly detection",
        "   Results >50KB flagged as suspicious",
        "",
        "4. PII sanitization for audit logs",
        "   salary, SSN, bank, email, phone → masked",
        "   e.g., 50000 → 50***00",
    ], title_color=GREEN)

_text_box(sl, Inches(0.4), Inches(6.3), Inches(12), Pt(20),
    "Both hooks log to AuditLog with case_id, run_id, tool_name, allowed/blocked, and details.",
    size=12, color=LIGHT)


# ============================================================
# SLIDE 11 — Caching
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "Caching Strategy", "In-memory TTL cache with sensitive-data blocking — 6 cached layers")

cache_items = [
    ("Bot Intent Classification", "30 min", "message (normalized) + role", "Same question from same role type → skip LLM"),
    ("Ticket Triage", "30 min", "category + subject + description", "Similar tickets get same classification"),
    ("Policy Knowledge", "1 hour", "query + country + category", "Policies rarely change — longest TTL"),
    ("HR Resolution", "15 min", "category + subject + balance state", "Balance in key → stale data not served"),
    ("Quality Validation", "15 min", "verdict + issues + agent statuses", "Same agent results → same validation"),
    ("Synthesize (Final Response)", "15 min", "category + subject + approval + context hash", "Same agent outputs → same final response"),
]

y = Inches(1.6)
for name, ttl, key, reason in cache_items:
    _rect(sl, Inches(0.4), y, Inches(12.5), Inches(0.72), RGBColor(0x20, 0x28, 0x45))
    _text_box(sl, Inches(0.6), y + Pt(3), Inches(3.2), Pt(18), name, size=12, color=ACCENT, bold=True)
    _text_box(sl, Inches(3.9), y + Pt(3), Inches(0.9), Pt(18), ttl, size=12, color=GREEN, bold=True)
    _text_box(sl, Inches(5.0), y + Pt(3), Inches(4), Pt(18), f"Key: {key}", size=11, color=YELLOW)
    _text_box(sl, Inches(0.6), y + Pt(26), Inches(12), Pt(18), reason, size=11, color=LIGHT)
    y += Inches(0.82)

_rect(sl, Inches(0.4), y + Pt(4), Inches(12.5), Inches(0.6), RGBColor(0x40, 0x15, 0x15))
_text_box(sl, Inches(0.6), y + Pt(8), Inches(12), Pt(24),
    "NEVER CACHED: payroll_support (salary data) and employee_info (PII) — blocked at cache layer, counter tracked as 'blocked_sensitive'",
    size=12, color=RED, bold=True)


# ============================================================
# SLIDE 12 — State Management
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "State Management — 6 Layers", "From per-request workflow state to persistent ticket lifecycle")

states = [
    ("1. TicketState (LangGraph)", "Per-run workflow state: 20+ fields flow through all 9 agents. Each node reads previous results, writes its own. Automatic merging.", ACCENT),
    ("2. SQLite Checkpointing", "Every step saved to data/checkpoints.sqlite. Resume from failure point — no re-running completed steps. Thread ID per run.", GREEN),
    ("3. Scratchpad (Per-Case)", "Agents leave notes for each other. 72hr TTL, 10KB max, PII-masked. Stored in CaseState DB table.", YELLOW),
    ("4. Database (Ticket Lifecycle)", "Persistent: open → pending → approved/closed. Append-only history JSON. Survives restarts.", ORANGE),
    ("5. In-Memory Runtime", "Cache, idempotency map, batch queue, notifications, token budget, alerts. Fast but lost on restart.", WHITE),
    ("6. UI Session", "Streamlit: st.session_state. React: AuthContext. Holds employee_id, role, token, chat_history.", LIGHT),
]
y = Inches(1.6)
for title, desc, color in states:
    _rect(sl, Inches(0.4), y, Inches(12.5), Inches(0.82), RGBColor(0x20, 0x28, 0x45))
    _text_box(sl, Inches(0.6), y + Pt(4), Inches(4), Pt(20), title, size=13, color=color, bold=True)
    _text_box(sl, Inches(4.8), y + Pt(4), Inches(8), Pt(50), desc, size=12, color=LIGHT)
    y += Inches(0.9)


# ============================================================
# SLIDE 13 — LangGraph vs LangChain
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "Why LangGraph, Not LangChain?", "Same team (LangChain Inc.) — different tools for different problems")

_card(sl, Inches(0.4), Inches(1.6), Inches(6), Inches(2.5),
    "LangChain — Good For", [
        "Linear LLM chains (prompt → LLM → output)",
        "RAG pipelines (retrieve → stuff → answer)",
        "Simple tool-calling agents",
        "Prompt templates + output parsers",
        "When flow is always the same sequence",
    ], title_color=GREEN)

_card(sl, Inches(6.8), Inches(1.6), Inches(6), Inches(2.5),
    "LangGraph — Good For", [
        "Multi-agent workflows with shared state",
        "Conditional branching (approve vs skip)",
        "Checkpointing (resume after failure)",
        "Dynamic agent dispatch at runtime",
        "Graph visualization of the flow",
    ], title_color=ACCENT)

_card(sl, Inches(0.4), Inches(4.3), Inches(12.4), Inches(2.8),
    "Why HireDesk Needs LangGraph", [
        "9 agents with 20+ shared state fields — LangGraph manages state automatically, LangChain passes outputs only",
        "Conditional routing: synthesize → approve (if needed) → close — LangGraph: one line. LangChain: nested if/else",
        "SQLite checkpointing built-in — crash at step 7? Resume from step 7. LangChain: build it yourself",
        "Dynamic dispatch: orchestrator picks different agents per ticket — LangChain chains are fixed sequences",
        "Graph structure makes the workflow visible and maintainable — not buried in a 200-line function",
    ], title_color=YELLOW)


# ============================================================
# SLIDE 14 — Token & Cost Optimization
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "Token & Cost Optimization", "6 techniques to reduce LLM spending")

techniques = [
    ("1. Response Caching (6 layers)", "Skip LLM entirely for repeated/similar inputs. 30min-1hr TTL. Direct token savings."),
    ("2. Model Routing (cheapest model)", "All calls route to gemini-3.5-flash-lite — the cheapest tier. $0.075/M input, $0.30/M output."),
    ("3. Max Output Token Limits", "Each call caps output: intent=256, validation=200, resolution=300, synthesis=512 tokens."),
    ("4. Per-Ticket Token Budget", "Hard limit: 2,000 tokens per ticket. Alert triggered if exceeded. Prevents runaway calls."),
    ("5. Daily Token Budget", "100,000 tokens/day global cap. Tracked in-memory, logged to audit when exceeded."),
    ("6. Rule-Based Fallbacks", "Every LLM call has a fallback. If Gemini fails → keyword matching, DB lookups, template responses. Zero tokens."),
]
y = Inches(1.6)
for title, desc in techniques:
    _rect(sl, Inches(0.4), y, Inches(12.5), Inches(0.82), RGBColor(0x20, 0x28, 0x45))
    _text_box(sl, Inches(0.6), y + Pt(4), Inches(4.5), Pt(20), title, size=13, color=ACCENT, bold=True)
    _text_box(sl, Inches(5.3), y + Pt(4), Inches(7.4), Pt(50), desc, size=12, color=LIGHT)
    y += Inches(0.9)


# ============================================================
# SLIDE 15 — Agent Context & Communication
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "Agent Communication & Context Preservation", "How 9 agents share information without losing context")

_card(sl, Inches(0.4), Inches(1.6), Inches(4), Inches(5),
    "Structured Message Protocol", [
        "Every agent returns the same structure:",
        '  { "agent": name,',
        '    "case_id": id,',
        '    "status": completed/failed/needs_approval,',
        '    "result": { domain-specific data },',
        '    "error": null or message }',
        "",
        "This ensures:",
        "• Any agent can read any other agent's output",
        "• Quality validation can check all results",
        "• Synthesize can combine all findings",
    ], title_color=ACCENT)

_card(sl, Inches(4.6), Inches(1.6), Inches(4), Inches(5),
    "Context Flows Through State", [
        "TicketState.agent_results is a dict:",
        '  { "triage": {...},',
        '    "employee_info": {...},',
        '    "policy_knowledge": {...},',
        '    "hr_resolution": {...},',
        '    "quality_validation": {...} }',
        "",
        "Each agent ADDS to this dict",
        "No agent OVERWRITES another's results",
        "Synthesize reads ALL results at the end",
        "History list tracks every step + timestamp",
    ], title_color=GREEN)

_card(sl, Inches(8.8), Inches(1.6), Inches(4), Inches(5),
    "Supporting Mechanisms", [
        "SCRATCHPAD — agents write notes",
        "  per-case, 72hr TTL, PII-masked",
        "",
        "UNIQUE IDs — every run tracked",
        "  case_id: HRT-YYYYMMDD-XXXXXX",
        "  run_id: UUID per workflow execution",
        "",
        "AUDIT LOG — full trace",
        "  case_id + run_id + step + actor",
        "  + action + details + timestamp",
        "",
        "CHECKPOINTING — no context loss",
        "  State persisted after every node",
    ], title_color=YELLOW)


# ============================================================
# SLIDE 16 — Governance & Security
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "Governance & Security", "7 governance mechanisms protecting the system")

gov = [
    ("AR1: Self-Approval Block", "Employee cannot approve their own ticket — enforced in code"),
    ("AR2: Backup Approver", "If no action in 4 hours → auto-escalate to backup approver"),
    ("AR3: Challenge Mechanism", "Employee can dispute any closed/approved ticket → human reviewer assigned"),
    ("AR6: Dry-Run Mode", "Simulate full workflow without changing any records — for testing"),
    ("AR8: Agent Register", "Every agent registered: ID, owner, version, tools, LLM usage, retirement date"),
    ("MT5: Token Budget", "Per-ticket (2,000) and daily (100,000) token limits with alerts"),
    ("OB6: Failure Alerts", "Consecutive failures, cost spikes, budget exceeded → alert created + logged"),
]
y = Inches(1.6)
for title, desc in gov:
    _rect(sl, Inches(0.4), y, Inches(12.5), Inches(0.68), RGBColor(0x20, 0x28, 0x45))
    _text_box(sl, Inches(0.6), y + Pt(6), Inches(3.5), Pt(20), title, size=13, color=ACCENT, bold=True)
    _text_box(sl, Inches(4.3), y + Pt(6), Inches(8.4), Pt(36), desc, size=13, color=WHITE)
    y += Inches(0.78)

_text_box(sl, Inches(0.4), y + Pt(8), Inches(12), Pt(24),
    "Security rules: No PII in code/prompts/logs. Critical rules in code, not prompts. Least-privilege access. "
    "Employees can always reach a human. Every action logged with case_id + user_id + action + result.",
    size=12, color=ORANGE, bold=True)


# ============================================================
# SLIDE 17 — End-to-End Flow (Visual)
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_title_bar(sl, "End-to-End Flow — Leave Request Example")

flow_visual = [
    '  Employee: "I want to take leave next week"',
    "  ─────────────────────────────────────────────────────────────────",
    "  STEP 1  │ ChatBot receives message",
    "  STEP 2  │ Gemini classifies intent → create_ticket (category: leave)",
    "  STEP 3  │ Ticket HRT-20261230-A1B2C3 created in SQLite",
    "  ─────────────────────────────────────────────────────────────────",
    "  STEP 4  │ INTAKE — sanitize input, check duplicates, set SLA due date",
    "  STEP 5  │ TRIAGE — Gemini confirms: leave / low priority",
    "  STEP 6  │ EMPLOYEE INFO — profile verified (6/6 fields complete)",
    "  STEP 7  │ ORCHESTRATOR — dispatches: [policy_knowledge, hr_resolution]",
    "  ─────────────────────────────────────────────────────────────────",
    "  STEP 8  │ PreToolUse hook → permission check: PASS",
    "  STEP 9  │ POLICY KNOWLEDGE — Gemini: 'Annual leave requires 5 days notice'",
    "  STEP 10 │ HR RESOLUTION — balance: 15 days left, Gemini writes response",
    "  STEP 11 │ PostToolUse hook → PII masked, no data leaks",
    "  ─────────────────────────────────────────────────────────────────",
    "  STEP 12 │ QUALITY VALIDATION — verdict: valid, 0 issues",
    "  STEP 13 │ SYNTHESIZE — Gemini writes clean response (no agent names)",
    "  STEP 14 │ CLOSE — status: needs_review, notification sent",
    "  ─────────────────────────────────────────────────────────────────",
    "  Response: 'Your leave request has been reviewed. Annual leave requires",
    "  5 days advance notice. You have 15 days remaining. Your request has",
    "  been submitted for HR review. You will be notified of the decision.'",
]
_bullet_slide(sl, Inches(0.6), Inches(1.4), Inches(12), Inches(5.8), flow_visual, size=12, color=GREEN, spacing=Pt(1))


# ============================================================
# SLIDE 18 — Summary / Thank You
# ============================================================
sl = prs.slides.add_slide(prs.slide_layouts[6])
_bg(sl)
_rect(sl, 0, Inches(2.5), W, Pt(3), ACCENT)

_text_box(sl, Inches(1), Inches(1.0), Inches(11), Inches(1), "HireDesk — Summary", size=42, color=ACCENT, bold=True, align=PP_ALIGN.CENTER)

summary = [
    "9 specialized AI agents orchestrated by LangGraph with SQLite checkpointing",
    "18 Gemini-classified intents covering all HR operations",
    "6-layer caching strategy saving tokens across every LLM call",
    "6-layer state management from per-request to persistent lifecycle",
    "Full security: hooks, RBAC, self-approval blocks, PII masking, audit trails",
    "7 governance mechanisms: backup approvers, challenges, budgets, alerts, dry-run",
    "Human-in-the-loop: pay/employment changes always need approval",
    "Employees can always reach a person — AI assists, never replaces",
]
_bullet_slide(sl, Inches(1.5), Inches(3.0), Inches(10), Inches(3.5), summary, size=16, color=WHITE, spacing=Pt(10))

_text_box(sl, Inches(1), Inches(6.3), Inches(11), Inches(0.6), "Thank You", size=28, color=ACCENT, bold=True, align=PP_ALIGN.CENTER)
_text_box(sl, Inches(1), Inches(6.8), Inches(11), Inches(0.4), "Jyothish Boyina  |  Perficient  |  December 2026", size=14, color=LIGHT, align=PP_ALIGN.CENTER)


# ============================================================
# SAVE
# ============================================================
prs.save(OUT)
print(f"PPT saved: {OUT}")
