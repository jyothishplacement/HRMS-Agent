"""Generate HireDesk project documentation PDF with flow diagrams."""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable,
)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.graphics import renderPDF

W, H = A4
PRIMARY = HexColor("#e8603c")
DARK = HexColor("#1a1a2e")
LIGHT_BG = HexColor("#faf5f0")
BORDER = HexColor("#ebe3da")
SUCCESS = HexColor("#2ecc71")
WARNING = HexColor("#f39c12")
DANGER = HexColor("#e74c3c")
INFO = HexColor("#3498db")
MUTED = HexColor("#6b6b80")
WHITE = white

styles = getSampleStyleSheet()

styles.add(ParagraphStyle("DocTitle", parent=styles["Title"], fontSize=28, textColor=DARK,
                          spaceAfter=6, fontName="Helvetica-Bold", alignment=TA_CENTER))
styles.add(ParagraphStyle("DocSubtitle", parent=styles["Normal"], fontSize=12, textColor=MUTED,
                          spaceAfter=20, alignment=TA_CENTER))
styles.add(ParagraphStyle("SectionHead", parent=styles["Heading1"], fontSize=18, textColor=PRIMARY,
                          spaceBefore=20, spaceAfter=10, fontName="Helvetica-Bold"))
styles.add(ParagraphStyle("SubHead", parent=styles["Heading2"], fontSize=14, textColor=DARK,
                          spaceBefore=14, spaceAfter=8, fontName="Helvetica-Bold"))
styles.add(ParagraphStyle("SubHead3", parent=styles["Heading3"], fontSize=11, textColor=DARK,
                          spaceBefore=10, spaceAfter=6, fontName="Helvetica-Bold"))
styles.add(ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14,
                          textColor=DARK, spaceAfter=8, alignment=TA_JUSTIFY))
styles.add(ParagraphStyle("BodySmall", parent=styles["Normal"], fontSize=9, leading=12,
                          textColor=MUTED, spaceAfter=6))
styles.add(ParagraphStyle("BulletItem", parent=styles["Normal"], fontSize=10, leading=14,
                          textColor=DARK, spaceAfter=4, leftIndent=20, bulletIndent=10))
styles.add(ParagraphStyle("TableCell", parent=styles["Normal"], fontSize=8.5, leading=11, textColor=DARK))
styles.add(ParagraphStyle("TableHeader", parent=styles["Normal"], fontSize=8.5, leading=11,
                          textColor=WHITE, fontName="Helvetica-Bold"))


def make_table(headers, rows, col_widths=None):
    # Creates a styled ReportLab table with alternating row colors and header formatting
    data = [headers] + rows
    if not col_widths:
        col_widths = [W * 0.85 / len(headers)] * len(headers)
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("FONTSIZE", (0, 1), (-1, -1), 8.5),
        ("LEADING", (0, 0), (-1, -1), 11),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_BG]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def draw_flow_box(d, x, y, w, h, text, color=DARK, text_color=WHITE):
    # Draws a rounded rectangle box with centered text for flow diagrams
    d.add(Rect(x, y, w, h, fillColor=color, strokeColor=None, rx=6, ry=6))
    d.add(String(x + w/2, y + h/2 - 4, text, fontSize=8, fillColor=text_color,
                 textAnchor="middle", fontName="Helvetica-Bold"))


def draw_arrow(d, x1, y1, x2, y2):
    # Draws a directional arrow line between two points with an arrowhead polygon
    d.add(Line(x1, y1, x2, y2, strokeColor=MUTED, strokeWidth=1.5))
    size = 4
    if y1 > y2:
        d.add(Polygon([x2-size, y2+size*2, x2+size, y2+size*2, x2, y2],
                       fillColor=MUTED, strokeColor=None))
    elif x1 < x2:
        d.add(Polygon([x2-size*2, y2-size, x2-size*2, y2+size, x2, y2],
                       fillColor=MUTED, strokeColor=None))


def workflow_diagram():
    # Creates the 9-agent workflow pipeline diagram showing intake through close stages
    d = Drawing(480, 320)
    d.add(Rect(0, 0, 480, 320, fillColor=WHITE, strokeColor=BORDER, rx=8, ry=8))
    d.add(String(240, 302, "9-Agent Workflow Pipeline", fontSize=11, fillColor=DARK,
                 textAnchor="middle", fontName="Helvetica-Bold"))

    steps = [
        ("Intake", MUTED), ("Triage Agent", PRIMARY), ("Employee Info", MUTED),
        ("Orchestrator", DARK), ("Subagents", PRIMARY), ("Quality Check", INFO),
        ("Synthesize", PRIMARY), ("Approve?", WARNING), ("Close", SUCCESS),
    ]

    bw, bh = 90, 28
    start_x = 20
    y_top = 260
    y_mid = 210
    y_bot = 160

    positions = []
    for i, (label, color) in enumerate(steps[:3]):
        x = start_x + i * (bw + 15)
        draw_flow_box(d, x, y_top, bw, bh, label, color)
        positions.append((x, y_top))

    for i, (label, color) in enumerate(steps[3:6]):
        x = start_x + i * (bw + 15)
        draw_flow_box(d, x, y_mid, bw, bh, label, color)
        positions.append((x, y_mid))

    for i, (label, color) in enumerate(steps[6:]):
        x = start_x + i * (bw + 15)
        draw_flow_box(d, x, y_bot, bw, bh, label, color)
        positions.append((x, y_bot))

    for i in range(2):
        draw_arrow(d, positions[i][0]+bw, positions[i][1]+bh/2,
                   positions[i+1][0], positions[i+1][1]+bh/2)
    draw_arrow(d, positions[2][0]+bw/2, positions[2][1],
               positions[3][0]+bw/2, positions[3][1]+bh)
    for i in range(3, 5):
        draw_arrow(d, positions[i][0]+bw, positions[i][1]+bh/2,
                   positions[i+1][0], positions[i+1][1]+bh/2)
    draw_arrow(d, positions[5][0]+bw/2, positions[5][1],
               positions[6][0]+bw/2, positions[6][1]+bh)
    for i in range(6, 8):
        draw_arrow(d, positions[i][0]+bw, positions[i][1]+bh/2,
                   positions[i+1][0], positions[i+1][1]+bh/2)

    # Subagent detail
    sub_y = 100
    subs = [("Policy", PRIMARY), ("HR Resol.", WARNING), ("Payroll", INFO), ("Project", MUTED)]
    for i, (label, color) in enumerate(subs):
        x = 50 + i * 105
        draw_flow_box(d, x, sub_y, 85, 24, label, color)
    d.add(String(240, sub_y - 16, "Dispatched by Orchestrator based on ticket category",
                 fontSize=7.5, fillColor=MUTED, textAnchor="middle"))

    # Status outcomes
    out_y = 40
    for i, (label, color) in enumerate([("closed", SUCCESS), ("open", INFO), ("pending", WARNING)]):
        x = 80 + i * 130
        draw_flow_box(d, x, out_y, 100, 24, label, color)
    d.add(String(80+50, out_y-14, "policy only", fontSize=7, fillColor=MUTED, textAnchor="middle"))
    d.add(String(210+50, out_y-14, "leave/join/access", fontSize=7, fillColor=MUTED, textAnchor="middle"))
    d.add(String(340+50, out_y-14, "salary/leaving/concern", fontSize=7, fillColor=MUTED, textAnchor="middle"))

    return d


def chatbot_flow_diagram():
    # Creates the chatbot intent flow diagram showing all 18 LLM-classified intents
    d = Drawing(480, 220)
    d.add(Rect(0, 0, 480, 220, fillColor=WHITE, strokeColor=BORDER, rx=8, ry=8))
    d.add(String(240, 202, "Chatbot Intent Flow (18 Intents, All LLM-Classified)", fontSize=11,
                 fillColor=DARK, textAnchor="middle", fontName="Helvetica-Bold"))

    draw_flow_box(d, 190, 165, 100, 28, "User Message", DARK)
    draw_arrow(d, 240, 165, 240, 150)
    draw_flow_box(d, 170, 125, 140, 28, "Gemini LLM Classify", PRIMARY)
    draw_arrow(d, 240, 125, 240, 110)

    intents_left = [
        ("create_ticket", PRIMARY), ("list_tickets", INFO),
        ("check_status", INFO), ("policy_question", SUCCESS),
        ("leave_balance", SUCCESS), ("payroll_info", SUCCESS),
    ]
    intents_right = [
        ("approve", WARNING), ("reject", DANGER),
        ("send_back", WARNING), ("challenge", DANGER),
        ("close/reopen", MUTED), ("escalate_human", DANGER),
    ]

    for i, (label, color) in enumerate(intents_left):
        draw_flow_box(d, 15, 85 - i*16, 110, 14, label, color, WHITE)
    for i, (label, color) in enumerate(intents_right):
        draw_flow_box(d, 355, 85 - i*16, 110, 14, label, color, WHITE)

    draw_flow_box(d, 165, 60, 150, 24, "9-Agent Pipeline", PRIMARY)
    d.add(String(240, 42, "create_ticket triggers full workflow", fontSize=7.5,
                 fillColor=MUTED, textAnchor="middle"))

    return d


def approval_flow_diagram():
    # Creates the human approval flow diagram showing approve/reject/send-back actions
    d = Drawing(480, 180)
    d.add(Rect(0, 0, 480, 180, fillColor=WHITE, strokeColor=BORDER, rx=8, ry=8))
    d.add(String(240, 162, "Human Approval Flow", fontSize=11, fillColor=DARK,
                 textAnchor="middle", fontName="Helvetica-Bold"))

    draw_flow_box(d, 10, 120, 100, 28, "Ticket Created", DARK)
    draw_arrow(d, 110, 134, 130, 134)
    draw_flow_box(d, 130, 120, 100, 28, "Agent Pipeline", PRIMARY)
    draw_arrow(d, 230, 134, 250, 134)
    draw_flow_box(d, 250, 120, 110, 28, "Needs Approval?", WARNING)

    draw_arrow(d, 305, 120, 305, 95)
    d.add(String(315, 100, "Yes", fontSize=8, fillColor=DANGER))
    draw_flow_box(d, 250, 68, 110, 28, "Status: pending", DANGER)

    draw_arrow(d, 360, 134, 390, 134)
    d.add(String(372, 140, "No", fontSize=8, fillColor=SUCCESS))
    draw_flow_box(d, 390, 120, 80, 28, "open/closed", SUCCESS)

    # Approval actions
    draw_arrow(d, 305, 68, 305, 50)
    actions = [("Approve", SUCCESS), ("Send Back", WARNING), ("Reject", DANGER)]
    for i, (label, color) in enumerate(actions):
        x = 160 + i * 110
        draw_flow_box(d, x, 20, 90, 24, label, color)
    d.add(String(240, 6, "HR Officer / Manager / Admin only. Self-approval blocked (AR1).",
                 fontSize=7, fillColor=MUTED, textAnchor="middle"))

    return d


def build_pdf():
    # Builds the complete HireDesk project documentation PDF with all sections, tables, and diagrams
    output_path = os.path.join(os.path.dirname(__file__), "HireDesk_Project_Documentation.pdf")
    doc = SimpleDocTemplate(output_path, pagesize=A4,
                            topMargin=2*cm, bottomMargin=2*cm,
                            leftMargin=2*cm, rightMargin=2*cm)
    story = []
    full_width = W - 4*cm

    # ═══════════════════════════════════════
    # COVER PAGE
    # ═══════════════════════════════════════
    story.append(Spacer(1, 80))
    story.append(Paragraph("HireDesk", styles["DocTitle"]))
    story.append(Paragraph("AI-Powered HR Ticket Management System", styles["DocSubtitle"]))
    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="60%", thickness=2, color=PRIMARY, spaceAfter=20))
    story.append(Paragraph("9-Agent Multi-Agent Architecture with LangGraph", styles["Body"]))
    story.append(Paragraph("Chatbot-First Interface with 18 LLM-Classified Intents", styles["Body"]))
    story.append(Paragraph("Human Approval Controls for Pay and Employment Changes", styles["Body"]))
    story.append(Spacer(1, 30))

    cover_data = [
        ["Technology", "Detail"],
        ["Language", "Python 3.11+"],
        ["LLM", "Google Gemini (gemini-3.5-flash-lite)"],
        ["Workflow", "LangGraph with SQLite checkpointer"],
        ["Backend", "FastAPI with SQLAlchemy 2.0"],
        ["Database", "SQLite (dev) / PostgreSQL (prod)"],
        ["Frontend", "React + Vite (5 screens)"],
        ["Tools", "MCP Server with 36 API endpoints"],
        ["Owner", "Jyothish Boyina"],
    ]
    story.append(make_table(cover_data[0], cover_data[1:], [full_width*0.3, full_width*0.7]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # TABLE OF CONTENTS
    # ═══════════════════════════════════════
    story.append(Paragraph("Contents", styles["SectionHead"]))
    toc = [
        "1. Project Overview",
        "2. Architecture and Workflow",
        "3. The 9 Agents",
        "4. Chatbot Interface (18 Intents)",
        "5. Human Approval and RBAC",
        "6. User Guide by Role",
        "7. Ticket Lifecycle",
        "8. Technology Stack",
        "9. Security and Safety",
        "10. API Endpoints",
        "11. Database Schema",
        "12. Test Scenarios",
    ]
    for item in toc:
        story.append(Paragraph(item, styles["Body"]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 1. PROJECT OVERVIEW
    # ═══════════════════════════════════════
    story.append(Paragraph("1. Project Overview", styles["SectionHead"]))
    story.append(Paragraph(
        "HireDesk is an AI-powered HR ticket management system that processes employee requests "
        "through a 9-agent pipeline. Employees interact primarily through a chatbot that understands "
        "natural language. The system handles leave requests, salary inquiries, policy questions, "
        "onboarding, access provisioning, and workplace concerns. Sensitive actions like pay changes "
        "require explicit human approval from HR officers or managers.",
        styles["Body"]))
    story.append(Paragraph("Key Capabilities", styles["SubHead"]))
    capabilities = [
        "Chatbot with 18 intents, all classified by Gemini LLM (no keyword rules)",
        "9-agent deterministic workflow pipeline with LangGraph",
        "Human approval gate for salary, leaving, and workplace concern categories",
        "Role-based access control for 5 roles across 11 employees in 3 countries",
        "Full audit trail with agent transparency (which agent did what and why)",
        "Policy Q&A with RAG-style retrieval from 8 approved HR policies",
        "Self-approval blocked in code (AR1), backup escalation after 4 hours (AR2)",
        "Employee challenge mechanism with assigned human reviewer (AR3)",
    ]
    for c in capabilities:
        story.append(Paragraph(f"\u2022 {c}", styles["BulletItem"]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 2. ARCHITECTURE AND WORKFLOW
    # ═══════════════════════════════════════
    story.append(Paragraph("2. Architecture and Workflow", styles["SectionHead"]))
    story.append(Paragraph(
        "The system follows a chatbot-first architecture. Every user interaction goes through "
        "the Gemini LLM for intent classification, then routes to the appropriate handler. "
        "Ticket creation triggers the full 9-agent LangGraph pipeline.",
        styles["Body"]))
    story.append(Paragraph("System Architecture", styles["SubHead"]))
    arch_data = [
        ["Layer", "Component", "Technology"],
        ["Frontend", "React UI (5 screens)", "React + Vite"],
        ["Frontend", "AI Chatbot (primary interface)", "Gemini LLM intent classification"],
        ["API", "MCP Server (36 endpoints)", "FastAPI"],
        ["Workflow", "9-agent pipeline", "LangGraph with SQLite checkpointer"],
        ["Agents", "4 LLM-powered + 5 rule-based", "Gemini 3.5 Flash Lite"],
        ["Database", "17 tables", "SQLite / PostgreSQL with SQLAlchemy"],
    ]
    story.append(make_table(arch_data[0], arch_data[1:], [full_width*0.15, full_width*0.4, full_width*0.45]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Workflow Pipeline Diagram", styles["SubHead"]))
    story.append(workflow_diagram())
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "The pipeline runs 9 steps: Intake sanitizes input and checks duplicates. "
        "Triage Agent classifies category, priority, and multi-area using Gemini. "
        "Employee Info checks record completeness. Orchestrator dispatches subagents "
        "based on category. Subagents process the request. Quality Validation checks "
        "all outputs. Synthesize combines results into a response naming each agent. "
        "Approve gate checks if human approval is needed. Close sets final status.",
        styles["Body"]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 3. THE 9 AGENTS
    # ═══════════════════════════════════════
    story.append(Paragraph("3. The 9 Agents", styles["SectionHead"]))
    agents_data = [
        ["#", "Agent", "LLM", "Purpose", "Stopping Condition"],
        ["1", "Ticket Orchestrator", "No", "Routes to right subagents by category", "Agents dispatched"],
        ["2", "Ticket Triage", "Yes", "Classifies category, priority, multi-area", "Classification returned"],
        ["3", "Policy Knowledge", "Yes", "Retrieves policies, synthesizes cited answer", "Answer or 'not found'"],
        ["4", "Employee Info", "No", "Checks employee record completeness", "Missing fields listed"],
        ["5", "HR Resolution", "Yes", "Handles leave, flags approval categories", "Resolution or approval flag"],
        ["6", "Payroll Support", "No", "Salary lookup, own-data-only access", "Data returned or access denied"],
        ["7", "Quality Validation", "Yes", "Validates all outputs before closure", "valid/incomplete/not_permitted"],
        ["8", "Project Management", "No", "Reports linked projects with detail", "Project data returned"],
        ["9", "Analytics", "No", "Aggregates ticket stats", "Stats returned"],
    ]
    story.append(make_table(agents_data[0], agents_data[1:],
                            [full_width*0.05, full_width*0.17, full_width*0.06, full_width*0.4, full_width*0.32]))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "4 agents use Gemini LLM for reasoning (Triage, Policy, HR Resolution, Quality Validation). "
        "5 are rule-based (Orchestrator, Employee Info, Payroll, Project Management, Analytics). "
        "Not all 9 run for every ticket. The Orchestrator decides which are needed based on category.",
        styles["Body"]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 4. CHATBOT INTERFACE
    # ═══════════════════════════════════════
    story.append(Paragraph("4. Chatbot Interface", styles["SectionHead"]))
    story.append(Paragraph(
        "The chatbot is the primary interface. All 18 intents are classified by Gemini LLM "
        "with no rule-based keyword matching. Each message goes through Gemini for classification, "
        "then routes to the appropriate handler.",
        styles["Body"]))
    story.append(chatbot_flow_diagram())
    story.append(Spacer(1, 12))

    intents_data = [
        ["Intent", "Who", "What it does"],
        ["greeting", "All", "Role-aware welcome with capabilities menu"],
        ["create_ticket", "All", "Creates ticket, runs 9-agent pipeline, shows response"],
        ["list_tickets", "All", "Lists my tickets or all pending (HR)"],
        ["check_status", "All", "Shows ticket detail with agent response"],
        ["policy_question", "All", "RAG: searches policies, Gemini synthesizes answer"],
        ["leave_balance", "All", "Shows annual + sick leave remaining"],
        ["payroll_info", "All", "Shows own salary (cross-employee blocked)"],
        ["approve_ticket", "HR/Admin", "Approves pending ticket, records in Approval table"],
        ["reject_ticket", "HR/Admin", "Rejects ticket, closes it, notifies employee"],
        ["send_back_ticket", "HR/Admin", "Returns ticket to employee for more info"],
        ["challenge_ticket", "Employee", "Challenges decision, assigns human reviewer"],
        ["close_ticket", "HR/Admin", "Closes a ticket"],
        ["reopen_ticket", "All", "Reopens a closed ticket (own or HR)"],
        ["escalate_ticket", "All", "Bumps priority to urgent"],
        ["reassign_ticket", "HR/Admin", "Reassigns ticket owner"],
        ["agent_activity", "All", "Shows full audit log per ticket"],
        ["escalate_human", "All", "Creates high-priority ticket for HR person"],
        ["general_question", "All", "Gemini answers any HR question"],
    ]
    story.append(make_table(intents_data[0], intents_data[1:],
                            [full_width*0.2, full_width*0.12, full_width*0.68]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 5. HUMAN APPROVAL AND RBAC
    # ═══════════════════════════════════════
    story.append(Paragraph("5. Human Approval and RBAC", styles["SectionHead"]))
    story.append(approval_flow_diagram())
    story.append(Spacer(1, 12))

    story.append(Paragraph("Ticket Outcome by Category", styles["SubHead"]))
    outcome_data = [
        ["Category", "Final Status", "Why", "Who acts next"],
        ["policy / policy_question", "closed", "Pure information, agent answered", "Nobody"],
        ["leave (balance > 0)", "open", "Needs manager to confirm absence", "HR / Manager reviews"],
        ["leave (balance = 0)", "pending", "Beyond entitlement", "HR must approve/reject"],
        ["salary", "pending", "Irreversible pay change", "HR must approve/reject"],
        ["leaving", "pending", "Employment termination", "HR must approve/reject"],
        ["workplace_concern", "pending", "Sensitive, needs judgment", "HR must approve/reject"],
        ["joining", "open", "Needs IT/HR onboarding action", "HR reviews and acts"],
        ["access", "open", "Needs access provisioning", "HR reviews and acts"],
    ]
    story.append(make_table(outcome_data[0], outcome_data[1:],
                            [full_width*0.22, full_width*0.12, full_width*0.33, full_width*0.33]))
    story.append(Spacer(1, 10))

    story.append(Paragraph("Role-Based Access", styles["SubHead"]))
    rbac_data = [
        ["Role", "Screens", "Can Approve", "Example Users"],
        ["Employee", "Dashboard, Tickets, Chat", "No", "E001-E005"],
        ["Manager", "+ Agents tab", "Yes (team)", "M001, M002"],
        ["HR Officer", "+ Agents, Telemetry", "Yes (all)", "E003, HR001, HR002"],
        ["Payroll Officer", "+ Agents tab", "Yes (salary)", "PAY001"],
        ["Admin", "All 5 screens", "Yes (all)", "admin"],
    ]
    story.append(make_table(rbac_data[0], rbac_data[1:],
                            [full_width*0.15, full_width*0.25, full_width*0.2, full_width*0.4]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 6. USER GUIDE BY ROLE
    # ═══════════════════════════════════════
    story.append(Paragraph("6. User Guide by Role", styles["SectionHead"]))

    story.append(Paragraph("Employee (E001, E002, E004, E005)", styles["SubHead"]))
    emp_steps = [
        "Log in and land on Chat. Say 'hello' to see what you can do.",
        "Ask a question: 'what is the remote work policy' gets a cited policy answer.",
        "Check leave: 'how many leave days do I have' shows your balance.",
        "Raise a ticket: 'I need 3 days leave next week' creates a ticket and runs the 9-agent pipeline.",
        "The response shows which agents ran and what each found.",
        "If the ticket needs approval, status is 'pending'. You'll be notified when HR acts.",
        "Disagree with a decision? Say 'I challenge HRT-...' to request human review.",
        "Need a person? Say 'talk to HR' to escalate directly.",
    ]
    for i, s in enumerate(emp_steps, 1):
        story.append(Paragraph(f"{i}. {s}", styles["BulletItem"]))

    story.append(Paragraph("HR Officer / Manager / Admin", styles["SubHead"]))
    hr_steps = [
        "Log in as E003 (HR Officer) or admin. Chat shows approval capabilities.",
        "Say 'show pending tickets' to see what needs your attention.",
        "Say 'approve HRT-... good performance review' to approve with a reason.",
        "Say 'reject HRT-... insufficient justification' to reject.",
        "Say 'send back HRT-...' to return a ticket for more information.",
        "Say 'reassign HRT-... to HR001' to transfer a ticket.",
        "Say 'what agents handled HRT-...' to see the full audit trail.",
        "Check Telemetry tab for token usage, cost, cache performance, and alerts.",
    ]
    for i, s in enumerate(hr_steps, 1):
        story.append(Paragraph(f"{i}. {s}", styles["BulletItem"]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 7. TICKET LIFECYCLE
    # ═══════════════════════════════════════
    story.append(Paragraph("7. Ticket Lifecycle", styles["SectionHead"]))
    lifecycle = [
        ["Stage", "What happens", "Who"],
        ["Created", "Employee raises ticket via chat or web form", "Employee"],
        ["Intake", "Sanitize input, check duplicates, set SLA due date", "System"],
        ["Triage", "Gemini classifies category, priority, multi-area", "Triage Agent (LLM)"],
        ["Employee Info", "Check employee record completeness", "Employee Info Agent"],
        ["Route", "Orchestrator dispatches needed subagents", "Ticket Orchestrator"],
        ["Execute", "Subagents process (policy, leave, payroll, project)", "Multiple agents"],
        ["Validate", "Quality check on all outputs", "Quality Validation Agent (LLM)"],
        ["Synthesize", "Gemini writes final response naming each agent", "Synthesize (LLM)"],
        ["Approve?", "If salary/leaving/concern: status=pending", "System (code-enforced)"],
        ["Approval", "HR approves, rejects, or sends back via chat", "HR/Manager/Admin"],
        ["Challenge", "Employee can dispute, human reviewer assigned", "Employee + Reviewer"],
        ["Close", "Final status: closed, open, or pending", "System"],
    ]
    story.append(make_table(lifecycle[0], lifecycle[1:],
                            [full_width*0.15, full_width*0.6, full_width*0.25]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 8. TECHNOLOGY STACK
    # ═══════════════════════════════════════
    story.append(Paragraph("8. Technology Stack", styles["SectionHead"]))
    stack_data = [
        ["Component", "Technology", "Why"],
        ["Language", "Python 3.11+", "LangGraph and FastAPI ecosystem"],
        ["LLM", "Gemini 3.5 Flash Lite", "High free-tier limit, fast, cheap"],
        ["Workflow", "LangGraph", "Deterministic multi-agent orchestration with checkpoints"],
        ["Backend API", "FastAPI", "Async, OpenAPI docs, type validation"],
        ["Database", "SQLite + SQLAlchemy 2.0", "Portable dev, Postgres-ready prod"],
        ["Frontend", "React 19 + Vite", "Fast builds, component-based"],
        ["MCP Server", "FastAPI-based", "Standard Model Context Protocol for tools"],
        ["Auth", "Token-based (MCP sessions)", "Per-request role verification"],
        ["Checkpointer", "SQLite Saver", "Workflow state persistence, crash recovery"],
        ["Coding", "Claude Code", "AI-assisted development with named owner"],
    ]
    story.append(make_table(stack_data[0], stack_data[1:],
                            [full_width*0.15, full_width*0.3, full_width*0.55]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 9. SECURITY AND SAFETY
    # ═══════════════════════════════════════
    story.append(Paragraph("9. Security and Safety", styles["SectionHead"]))
    security = [
        ["Rule", "Requirement", "How enforced"],
        ["Pay changes need approval", "AG3, SP2", "Code in workflow approve_node, not LLM prompt"],
        ["Self-approval blocked", "AR1", "case_update checks caller != ticket.employee_id"],
        ["Least-privilege access", "SP3, AP7", "Payroll: own data only. Cross-employee blocked in code"],
        ["Input sanitization", "SP1", "sanitize_input() on all ticket text, injection patterns blocked"],
        ["PII masking in logs", "OB4, SP5", "PostToolUse hook masks salary, bank, SSN fields"],
        ["Audit trail", "SP4, OB1", "Every action logged: case_id, actor, action, timestamp"],
        ["Backup approver", "AR2", "Stale approvals escalated after 4 hours"],
        ["Employee challenge", "AR3", "challenge_outcome() assigns reviewer, ticket reopened"],
        ["No secrets in code", "SP3", "API keys from .env only, validate_env() on startup"],
        ["Duplicate detection", "AR4", "detect_duplicate() checks open tickets by employee"],
    ]
    story.append(make_table(security[0], security[1:],
                            [full_width*0.25, full_width*0.12, full_width*0.63]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 10. API ENDPOINTS
    # ═══════════════════════════════════════
    story.append(Paragraph("10. API Endpoints (36 total)", styles["SectionHead"]))
    api_groups = [
        ("Auth", [("POST /mcp/signin", "Sign in, get token"), ("POST /mcp/signout", "Sign out")]),
        ("Tickets", [
            ("POST /mcp/tools/case_create", "Create ticket"),
            ("POST /mcp/tools/case_update", "Update: assign, approve, reject, send_back, close, reopen"),
            ("GET /mcp/tools/case_get/{id}", "Get ticket details"),
            ("POST /mcp/tools/search", "Search tickets (RBAC-filtered)"),
            ("POST /mcp/tools/run_workflow", "Run 9-agent pipeline"),
            ("GET /mcp/tools/approvals/{id}", "Get approval records"),
        ]),
        ("Chatbot", [("POST /mcp/bot/chat", "18-intent chatbot"), ("GET /mcp/bot/suggestions", "Quick replies")]),
        ("Governance", [
            ("POST /mcp/governance/challenge", "Employee challenge"),
            ("GET /mcp/governance/alerts", "Active alerts"),
            ("GET /mcp/governance/agent_register", "9 agents with metadata"),
        ]),
    ]
    for group, endpoints in api_groups:
        story.append(Paragraph(group, styles["SubHead3"]))
        rows = [[e[0], e[1]] for e in endpoints]
        story.append(make_table(["Endpoint", "Description"], rows, [full_width*0.45, full_width*0.55]))
        story.append(Spacer(1, 6))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 11. DATABASE SCHEMA
    # ═══════════════════════════════════════
    story.append(Paragraph("11. Database Schema (17 tables)", styles["SectionHead"]))
    db_data = [
        ["Table", "Rows", "Purpose"],
        ["employees", "11", "All staff: 5 employees, 2 managers, 3 HR, 1 payroll, 1 admin"],
        ["tickets", "5+", "HR tickets with status, response, history, attachments"],
        ["policies", "8", "Approved HR policies with version and effective dates"],
        ["leave_balances", "20", "Annual + sick leave per employee"],
        ["payroll", "10", "Salary records (all employees)"],
        ["approvals", "0+", "Approve/reject/send_back records with reason"],
        ["audit_log", "0+", "Every agent action, tool call, approval logged"],
        ["projects", "3", "HR Migration, Onboarding Revamp, Payroll Automation"],
        ["milestones", "6", "Project milestones with due dates and status"],
        ["tasks", "10", "Project tasks with owner, priority, due date"],
        ["subtasks", "5", "Including 1 blocked with reason"],
        ["case_state", "0+", "Workflow state for crash recovery"],
        ["case_history", "0+", "Historical snapshots at each step"],
        ["provider_config", "0+", "LLM provider settings"],
    ]
    story.append(make_table(db_data[0], db_data[1:],
                            [full_width*0.18, full_width*0.08, full_width*0.74]))
    story.append(PageBreak())

    # ═══════════════════════════════════════
    # 12. TEST SCENARIOS
    # ═══════════════════════════════════════
    story.append(Paragraph("12. Test Scenarios (30 cases)", styles["SectionHead"]))
    test_data = [
        ["#", "Scenario", "Login", "Expected"],
        ["1", "Greeting shows role menu", "E001/employee", "No approve options shown"],
        ["2", "Check leave balance", "E001/employee", "Annual: 20d, Sick: 8d"],
        ["3", "Policy question", "E001/employee", "Cites Remote Work Policy (US)"],
        ["4", "Create salary ticket", "E001/employee", "Status: pending (needs approval)"],
        ["5", "Self-approve blocked", "E001/employee", "Error: cannot approve own ticket"],
        ["6", "HR sees pending tickets", "E003/hr_officer", "Lists pending ticket from #4"],
        ["7", "HR approves ticket", "E003/hr_officer", "Ticket approved, employee notified"],
        ["8", "Agent activity audit", "E003/hr_officer", "Shows all 6 agents that ran"],
        ["9", "Leave request stays open", "E004/employee", "Status: open (needs HR review)"],
        ["10", "Employee challenges", "E004/employee", "Challenge submitted, reviewer assigned"],
        ["11", "Cross-employee salary blocked", "E001/employee", "Only own salary shown"],
        ["12", "Manager sees team only", "M001/manager", "Sees E001, E002 tickets only"],
        ["13", "Policy auto-closes", "E001/employee", "Status: closed (informational)"],
        ["14", "Payroll officer login", "PAY001/payroll_officer", "Can approve salary tickets"],
        ["15", "Workplace concern pending", "E005/employee", "Status: pending (sensitive)"],
    ]
    story.append(make_table(test_data[0], test_data[1:],
                            [full_width*0.05, full_width*0.35, full_width*0.2, full_width*0.4]))

    story.append(Spacer(1, 30))
    story.append(HRFlowable(width="100%", thickness=1, color=BORDER, spaceAfter=10))
    story.append(Paragraph(
        "Generated by HireDesk documentation system. "
        "All data is invented. No real employee information is used.",
        styles["BodySmall"]))

    doc.build(story)
    print(f"PDF generated: {output_path}")
    return output_path


if __name__ == "__main__":
    build_pdf()
