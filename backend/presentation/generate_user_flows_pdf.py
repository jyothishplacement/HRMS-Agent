"""Generate HireDesk User Flows PDF — client-friendly document covering
every scenario from every role."""
import os
from fpdf import FPDF

def _a(text):
    """Replace unicode chars that latin-1 can't handle."""
    return (text
        .replace("\u2014", "--")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2022", "*")
        .replace("\u2026", "...")
        .replace("\u2192", "->")
        .replace("\u2260", "!=")
        .replace("\u2713", "[Y]")
        .replace("\u2717", "[N]")
        .replace("\u2716", "[N]")
        .replace("\u2714", "[Y]")
        .replace("\u25cf", "*")
        .replace("\u25cb", "o")
        .replace("\u25ba", ">")
        .replace("\u25b6", ">")
        .replace("\u2502", "|")
        .replace("\u250c", "+")
        .replace("\u2510", "+")
        .replace("\u2514", "+")
        .replace("\u2518", "+")
        .replace("\u2500", "-")
        .replace("\u251c", "+")
        .replace("\u2524", "+")
        .replace("\u252c", "+")
        .replace("\u2534", "+")
        .replace("\u253c", "+")
        .replace("\u2588", "#")
        .replace("\u2591", ".")
        .replace("\u25a0", "#")
        .replace("\u25a1", "o")
        .replace("\u2605", "*")
        .replace("\u2606", "*")
        .replace("\u00d7", "x")
        .replace("\u2610", "[ ]")
        .replace("\u2611", "[x]")
        .replace("\u2612", "[x]")
    )

OUT = os.path.join(os.path.dirname(__file__), "HireDesk_User_Flows.pdf")

# Colors
BLUE = (0, 80, 160)
DARK = (30, 30, 30)
GRAY = (120, 120, 120)
WHITE = (255, 255, 255)
LIGHT_BLUE = (230, 240, 255)
LIGHT_GREEN = (230, 255, 230)
LIGHT_RED = (255, 230, 230)
LIGHT_YELLOW = (255, 250, 220)
LIGHT_GRAY = (245, 245, 245)
GREEN = (0, 130, 60)
RED = (180, 30, 30)
ORANGE = (200, 120, 0)


class PDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(*GRAY)
            self.cell(0, 8, "HireDesk - User Flows & Role Scenarios", align="L")
            self.cell(0, 8, f"Page {self.page_no()}", align="R", new_x="LMARGIN", new_y="NEXT")
            self.set_draw_color(*GRAY)
            self.line(10, 14, 200, 14)
            self.ln(4)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*GRAY)
        self.cell(0, 8, "Jyothish Boyina | Perficient | December 2026", align="C")

    def section(self, title, level=1):
        sizes = {1: 18, 2: 14, 3: 11}
        self.set_font("Helvetica", "B", sizes.get(level, 11))
        self.set_text_color(*BLUE)
        self.ln(6 if level == 1 else 3)
        self.cell(0, 8, _a(title), new_x="LMARGIN", new_y="NEXT")
        if level == 1:
            self.set_draw_color(*BLUE)
            self.set_line_width(0.5)
            self.line(10, self.get_y(), 200, self.get_y())
            self.set_line_width(0.2)
        self.ln(2)

    def body(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(*DARK)
        self.multi_cell(0, 5.5, _a(text))
        self.ln(1)

    def bold_body(self, text):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(*DARK)
        self.multi_cell(0, 5.5, _a(text))
        self.ln(1)

    def italic_body(self, text, color=GRAY):
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(*color)
        self.multi_cell(0, 5, _a(text))
        self.set_text_color(*DARK)
        self.ln(1)

    def bullet(self, items, indent=15):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(*DARK)
        for item in items:
            self.set_x(indent)
            self.multi_cell(190 - indent + 10, 5.5, _a("  *  " + item))
        self.ln(1)

    def numbered(self, items, indent=15):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(*DARK)
        for i, item in enumerate(items, 1):
            self.set_x(indent)
            self.multi_cell(190 - indent + 10, 5.5, _a(f"  {i}. {item}"))
        self.ln(1)

    def table(self, headers, rows, col_widths=None):
        if col_widths is None:
            col_widths = [190 / len(headers)] * len(headers)
        self.set_font("Helvetica", "B", 9)
        self.set_fill_color(*BLUE)
        self.set_text_color(*WHITE)
        for i, h in enumerate(headers):
            self.cell(col_widths[i], 7, _a(h), border=1, fill=True, align="C")
        self.ln()
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*DARK)
        fill = False
        for row in rows:
            if fill:
                self.set_fill_color(*LIGHT_BLUE)
            else:
                self.set_fill_color(*WHITE)
            for i, cell in enumerate(row):
                self.cell(col_widths[i], 7, _a(str(cell)[:70]), border=1, fill=True)
            self.ln()
            fill = not fill
        self.ln(2)

    def callout(self, title, text, bg_color=LIGHT_BLUE):
        self.set_fill_color(*bg_color)
        self.set_draw_color(*BLUE)
        y_start = self.get_y()
        self.rect(10, y_start, 190, 18, style="DF")
        self.set_xy(14, y_start + 2)
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*BLUE)
        self.cell(0, 5, _a(title))
        self.set_xy(14, y_start + 8)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*DARK)
        self.multi_cell(182, 4.5, _a(text))
        self.set_y(y_start + 20)

    def flow_step(self, actor, action, detail="", is_system=False):
        if is_system:
            self.set_fill_color(*LIGHT_GRAY)
        else:
            self.set_fill_color(*WHITE)
        y = self.get_y()
        if y > 260:
            self.add_page()
            y = self.get_y()
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*BLUE if is_system else GREEN if actor == "System" else DARK)
        self.set_x(12)
        self.cell(35, 6, _a(actor), border=0)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*DARK)
        self.cell(155, 6, _a(action), border=0)
        self.ln()
        if detail:
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(*GRAY)
            self.set_x(49)
            self.multi_cell(151, 4.5, _a(detail))
            self.set_text_color(*DARK)

    def flow_arrow(self):
        self.set_x(30)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*GRAY)
        self.cell(0, 4, "|", new_x="LMARGIN", new_y="NEXT")
        self.set_x(30)
        self.cell(0, 4, "v", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(*DARK)


pdf = PDF()
pdf.set_auto_page_break(auto=True, margin=20)

# ================================================================
# TITLE PAGE
# ================================================================
pdf.add_page()
pdf.ln(30)
pdf.set_font("Helvetica", "B", 36)
pdf.set_text_color(*BLUE)
pdf.cell(0, 15, "HireDesk", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "", 20)
pdf.set_text_color(60, 60, 60)
pdf.cell(0, 10, "User Flows & Role Scenarios", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.ln(8)
pdf.set_font("Helvetica", "", 13)
pdf.cell(0, 7, "Complete guide to every user interaction", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.cell(0, 7, "across all 5 roles", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.ln(20)
pdf.set_draw_color(*BLUE)
pdf.set_line_width(0.5)
pdf.line(60, pdf.get_y(), 150, pdf.get_y())
pdf.set_line_width(0.2)
pdf.ln(20)
pdf.set_font("Helvetica", "", 11)
pdf.set_text_color(*DARK)
pdf.cell(0, 7, "5 Roles  |  13 Employees  |  18 Intents  |  19 User Flows  |  9 AI Agents", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.ln(30)
pdf.set_font("Helvetica", "I", 12)
pdf.set_text_color(*GRAY)
pdf.cell(0, 7, "Jyothish Boyina  |  Perficient  |  December 2026", align="C", new_x="LMARGIN", new_y="NEXT")

# ================================================================
# TABLE OF CONTENTS
# ================================================================
pdf.add_page()
pdf.section("Table of Contents")
toc = [
    "1. The 5 Roles -- Who Uses HireDesk",
    "2. Employee Directory (13 Users Across 3 Countries)",
    "3. How Ticket Routing Works (Country + Role + Workload)",
    "4. Flow 1: Employee Raises a Leave Request (Auto-Resolved)",
    "5. Flow 2: Employee Raises a Salary Concern (Needs Approval)",
    "6. Flow 3: Employee Asks a Policy Question (No Ticket)",
    "7. Flow 4: Employee Checks Ticket Status",
    "8. Flow 5: Employee Challenges a Decision",
    "9. Flow 6: Employee Requests a Human",
    "10. Flow 7: Employee Views Leave Balance / Payroll",
    "11. Flow 8: HR Officer Approves a Ticket",
    "12. Flow 9: HR Officer Rejects a Ticket",
    "13. Flow 10: HR Officer Sends Back for More Info",
    "14. Flow 11: HR Officer Reassigns a Ticket",
    "15. Flow 12: HR Officer Escalates Priority",
    "16. Flow 13: Manager Approves Direct Report's Ticket",
    "17. Flow 14: Payroll Officer Approves a Salary Ticket",
    "18. Flow 15: Self-Approval Block (Any Approver Role)",
    "19. Flow 16: Stale Approval Auto-Escalation (Role-Based)",
    "20. Flow 17: Admin Views Telemetry & Agent Activity",
    "21. Flow 18: Dry-Run (Preview Without Changes)",
    "22. Role Permission Matrix",
    "23. Routing Examples -- Every Category, Every Country",
    "24. Auto-Resolved vs. Human-Required Scenarios",
    "25. Safety Guarantees",
]
pdf.bullet(toc)

# ================================================================
# 1. THE 5 ROLES
# ================================================================
pdf.add_page()
pdf.section("1. The 5 Roles -- Who Uses HireDesk")
pdf.body("HireDesk supports 5 distinct roles. Each role sees different data and has different permissions.")
pdf.table(
    ["Role", "Who They Are", "What They Can Do"],
    [
        ["Employee", "Any staff member", "Raise tickets, check status, ask questions, challenge"],
        ["Manager", "Team lead", "Employee actions + approve/reject for direct reports"],
        ["HR Officer", "HR team member", "Full ticket control, all employees, telemetry"],
        ["Payroll Officer", "Finance/payroll team", "Approve salary tickets, view payroll data"],
        ["Admin", "System administrator", "Everything -- full access to all features"],
    ],
    [30, 40, 120],
)
pdf.callout(
    "Key Principle",
    "Every role can raise tickets and talk to the AI chatbot. The difference is what they can approve, who they can see, and what admin tools they access.",
)

# ================================================================
# 2. EMPLOYEE DIRECTORY
# ================================================================
pdf.add_page()
pdf.section("2. Employee Directory (13 Users Across 3 Countries)")
pdf.body("Every employee has a country, a role, and a reporting manager. The system uses these to decide who approves what.")

pdf.section("US Region", 2)
pdf.table(
    ["ID", "Name", "Role", "Manager", "Password"],
    [
        ["E001", "Alice Johnson", "Employee (Engineering)", "M001", "e001"],
        ["E002", "Bob Smith", "Employee (Engineering)", "M001", "e002"],
        ["M001", "Frank Miller", "Manager (Engineering)", "--", "m001"],
        ["HR003", "Sarah Turner", "HR Officer (HR)", "M001", "hr003"],
        ["admin", "System Admin", "Admin (IT)", "--", "admin123"],
    ],
    [18, 40, 50, 20, 20],
)

pdf.section("UK Region", 2)
pdf.table(
    ["ID", "Name", "Role", "Manager", "Password"],
    [
        ["E003", "Carol Davis", "HR Officer (HR)", "M002", "e003"],
        ["M002", "Grace Chen", "Manager (HR)", "--", "m002"],
        ["HR001", "Hannah Brooks", "HR Officer (HR)", "M002", "hr001"],
        ["PAY001", "James Wright", "Payroll Officer (Finance)", "M002", "pay001"],
    ],
    [18, 40, 50, 20, 20],
)

pdf.section("India Region", 2)
pdf.table(
    ["ID", "Name", "Role", "Manager", "Password"],
    [
        ["E004", "David Lee", "Employee (Finance)", "M002", "e004"],
        ["E005", "Emma Wilson", "Employee (Finance)", "M002", "e005"],
        ["HR002", "Ian Clarke", "HR Officer (HR)", "M002", "hr002"],
        ["PAY002", "Ravi Patel", "Payroll Officer (Finance)", "M002", "pay002"],
    ],
    [18, 40, 50, 20, 20],
)

pdf.callout(
    "Why This Matters",
    "Each region has its own HR officer and payroll officer. The system routes tickets to the right person in the right country automatically.",
    LIGHT_GREEN,
)

# ================================================================
# 3. HOW ROUTING WORKS
# ================================================================
pdf.add_page()
pdf.section("3. How Ticket Routing Works")
pdf.body("When a ticket needs approval, the system picks the right person using 3 rules in priority order:")

pdf.section("Rule 1: Category determines which ROLE approves", 2)
pdf.table(
    ["Ticket Category", "Approver Role", "Why"],
    [
        ["Leave", "Employee's Manager", "Manager knows the team schedule"],
        ["Access request", "Employee's Manager", "Manager controls team access"],
        ["Salary concern", "Payroll Officer", "Payroll team handles pay issues"],
        ["Leaving / offboarding", "HR Officer", "HR manages employment changes"],
        ["Joining / onboarding", "HR Officer", "HR manages new hires"],
        ["Workplace concern", "HR Officer (skip manager)", "Sensitive -- manager may be involved"],
        ["Policy question", "No approver needed", "Answered automatically by AI"],
    ],
    [38, 42, 110],
)

pdf.section("Rule 2: Country matching", 2)
pdf.body("Once the system knows which ROLE should approve, it finds someone with that role in the SAME COUNTRY as the employee. This ensures local context -- an India HR officer handles India employee issues.")
pdf.bullet([
    "India employee raises leaving ticket -> India HR officer (HR002 Ian)",
    "US employee raises leaving ticket -> US HR officer (HR003 Sarah)",
    "India employee raises salary ticket -> India payroll (PAY002 Ravi)",
    "UK employee raises salary ticket -> UK payroll (PAY001 James)",
    "If no one with that role exists in the employee's country -> fall back to any country",
])

pdf.section("Rule 3: Workload balancing", 2)
pdf.body("If multiple people match (same role + same country), the system picks the one with the fewest open tickets. This prevents one person from getting overloaded.")

pdf.section("Escalation chain (if approver doesn't act in 4 hours):", 2)
pdf.table(
    ["Primary Approver", "Escalates To", "Example"],
    [
        ["Manager", "HR Officer", "M001 doesn't act -> HR003 Sarah takes over"],
        ["Payroll Officer", "HR Officer", "PAY001 doesn't act -> E003 Carol takes over"],
        ["HR Officer", "Admin", "E003 doesn't act -> System Admin takes over"],
    ],
    [45, 45, 100],
)

pdf.callout(
    "Client Takeaway",
    "The system is not random. It uses the employee's reporting relationship, country, and workload to route every ticket to the most appropriate person. If that person doesn't act, it escalates automatically.",
    LIGHT_BLUE,
)

# ================================================================
# 4. FLOW 1: LEAVE REQUEST (AUTO)
# ================================================================
pdf.add_page()
pdf.section("4. Flow 1: Employee Raises a Leave Request")
pdf.italic_body("Scenario: An employee wants to take 3 days of leave next week. This is a routine request that the system resolves automatically.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "Employee types in the chatbot: \"I need 3 days of leave next week\"",
    "System sanitizes input -- checks for injection attacks, cleans the message",
    "Gemini AI classifies the intent as \"create_ticket\" with category \"leave\"",
    "System checks for duplicate tickets from this employee in the last 24 hours",
    "Ticket created: HRT-20261230-A1B2C3 (category: leave, priority: medium)",
    "SLA clock starts: medium priority = must respond within 1 hour, resolve within 24 hours",
    "9-agent workflow pipeline starts automatically:",
    "    - Triage Agent confirms: leave request, medium priority",
    "    - Employee Info Agent verifies the employee's identity",
    "    - Orchestrator (Gemini) analyzes content, picks: Policy Knowledge + HR Resolution",
    "    - Policy Knowledge Agent finds the leave policy, cites version number",
    "    - HR Resolution Agent checks leave balance (15 days remaining)",
    "    - Quality Validation Agent checks all outputs -- no issues found",
    "    - Synthesize step: Gemini writes a friendly response to the employee",
    "    - Forbidden promise check: response doesn't promise anything inappropriate",
    "Leave + medium priority = no human approval needed",
    "Ticket auto-closes. Employee is notified.",
    "Employee sees response: \"Your leave request has been processed. Per Leave Policy v2.3, you have 15 days remaining...\"",
])

pdf.callout(
    "Client Takeaway",
    "Simple leave requests are fully automated -- no human needed. Employee gets an answer in seconds, not days. The AI cites the actual policy version.",
    LIGHT_GREEN,
)

# ================================================================
# 3. FLOW 2: SALARY (APPROVAL)
# ================================================================
pdf.add_page()
pdf.section("5. Flow 2: Employee Raises a Salary Concern")
pdf.italic_body("Scenario: An employee believes their salary is incorrect. This is a pay-related concern that always requires human approval.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "Employee types: \"I think my salary is wrong this month\"",
    "Gemini classifies: intent = create_ticket, category = salary, priority = high",
    "Ticket created and 9-agent pipeline runs:",
    "    - Triage Agent confirms: salary, high priority",
    "    - Payroll Support Agent looks up employee's own salary data",
    "    - HR Resolution Agent flags: salary + high priority = APPROVAL REQUIRED",
    "    - Quality Validation Agent confirms approval flag is set",
    "    - Synthesize step writes response explaining the situation",
    "Orchestrator (Gemini) analyzes the ticket and decides: needs payroll + employee info agents",
    "Guardrails enforce: salary + high priority = APPROVAL REQUIRED (code rule, not LLM)",
    "Approver resolved: category=salary -> Payroll Officer in employee's country",
    "    - If employee is in India -> PAY002 Ravi Patel gets the ticket",
    "    - If employee is in UK -> PAY001 James Wright gets the ticket",
    "Ticket status set to PENDING, ticket.owner set to the assigned Payroll Officer",
    "Payroll Officer receives notification: \"Ticket HRT-xxx needs your approval (salary, high)\"",
    "Employee sees: \"Your salary concern requires approval. It has been assigned to Ravi Patel (Payroll Officer) for review.\"",
    "Employee waits for human decision (see Flow 8 or Flow 9)",
])

pdf.callout(
    "Client Takeaway",
    "Pay-related changes are NEVER auto-approved. The system automatically routes them to the Payroll Officer in the employee's country. If that person doesn't act in 4 hours, it escalates to HR.",
    LIGHT_YELLOW,
)

# ================================================================
# 4. FLOW 3: POLICY QUESTION (NO TICKET)
# ================================================================
pdf.add_page()
pdf.section("6. Flow 3: Employee Asks a Policy Question")
pdf.italic_body("Scenario: An employee wants to know the remote work policy. No ticket is created -- the AI answers directly.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "Employee types: \"What is the remote work policy?\"",
    "Gemini classifies: intent = policy_question (not create_ticket)",
    "System searches the policy database by employee's country and keywords",
    "Top matching policies retrieved (ranked by relevance score)",
    "Gemini synthesizes an answer using ONLY the matched policies",
    "Response includes policy citations: title, version number",
    "No ticket created. No workflow triggered. Direct answer.",
    "Employee sees: \"Per Remote Work Policy v1.2: Employees may work remotely up to 3 days per week with manager approval...\"",
])

pdf.callout(
    "Client Takeaway",
    "Quick policy questions don't create tickets or waste HR time. The AI answers directly from the policy database with source citations so the employee can trust the answer.",
    LIGHT_GREEN,
)

# ================================================================
# 5. FLOW 4: CHECK STATUS
# ================================================================
pdf.section("7. Flow 4: Employee Checks Ticket Status")
pdf.italic_body("Scenario: An employee wants to know what's happening with their request.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "Employee types: \"What's happening with my ticket?\" or \"Check HRT-20261230-ABC123\"",
    "Gemini classifies: intent = check_status",
    "System finds the ticket (by ID, or gets the latest ticket for this employee)",
    "RBAC check: does this employee own this ticket? If not, access denied.",
    "Employee sees full ticket details: subject, category, priority, status, owner",
    "If there's an AI response, it's displayed",
    "If pending approval: \"This ticket is awaiting HR approval\"",
    "If closed: \"This ticket is resolved. Say 'challenge' if you disagree.\"",
])

# ================================================================
# 6. FLOW 5: CHALLENGE
# ================================================================
pdf.add_page()
pdf.section("8. Flow 5: Employee Challenges a Decision")
pdf.italic_body("Scenario: An employee's ticket was rejected and they disagree with the decision.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "Employee types: \"I disagree with the decision on my ticket\"",
    "Gemini classifies: intent = challenge_ticket",
    "System verifies: Is this the employee's own ticket? (Must be.)",
    "System verifies: Is the ticket closed or approved? (Must be -- can't challenge open tickets.)",
    "Challenge ID created: CHG-A1B2C3D4",
    "Human reviewer automatically assigned based on ticket category",
    "Ticket status changes to PENDING REVIEW",
    "Employee sees: \"Challenge CHG-xxx submitted. Reviewer E003 will review your case.\"",
    "The assigned reviewer sees the challenge in their queue and reviews it manually",
])

pdf.callout(
    "Client Takeaway",
    "Employees can ALWAYS challenge any AI decision. A human reviewer is automatically assigned. The system never has the final word on disputes.",
    LIGHT_GREEN,
)

# ================================================================
# 7. FLOW 6: ESCALATE TO HUMAN
# ================================================================
pdf.section("9. Flow 6: Employee Requests a Human")
pdf.italic_body("Scenario: An employee needs to talk to a person -- perhaps about harassment or a sensitive matter.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "Employee types: \"I need to speak to someone\" or \"This is about harassment\"",
    "Gemini classifies: intent = escalate_human",
    "System creates a HIGH PRIORITY ticket (category: workplace_concern)",
    "NO AI processing -- the ticket goes straight to HR, bypassing all agents",
    "Ticket status set to PENDING immediately",
    "HR Officer receives urgent notification",
    "Employee sees: \"Ticket HRT-xxx created and escalated to HR. Someone will reach out to you personally.\"",
    "HR contacts the employee directly (outside the system)",
])

pdf.callout(
    "Client Takeaway",
    "Sensitive matters (harassment, bullying, distress) bypass ALL AI agents and go directly to a human. The employee can reach a person at any time, from any screen.",
    LIGHT_YELLOW,
)

# ================================================================
# 8. FLOW 7: LEAVE / PAYROLL CHECK
# ================================================================
pdf.add_page()
pdf.section("10. Flow 7: Employee Views Leave Balance / Payroll")
pdf.italic_body("Scenario: An employee wants to check how many leave days they have or see their salary info.", DARK)
pdf.ln(2)

pdf.bold_body("Leave balance:")
pdf.numbered([
    "Employee types: \"How many leave days do I have?\"",
    "Gemini classifies: intent = leave_balance",
    "System looks up leave balances in the database (own data only)",
    "Employee sees: \"Annual: 15 days remaining (used 5 of 20, 2026). Sick: 8 days remaining.\"",
])
pdf.ln(1)
pdf.bold_body("Payroll info:")
pdf.numbered([
    "Employee types: \"What's my salary?\"",
    "Gemini classifies: intent = payroll_info",
    "System looks up payroll record (own data ONLY -- cannot see anyone else's)",
    "Employee sees: \"Salary: 85,000 USD. Payment date: 25th.\"",
])

pdf.callout(
    "Client Takeaway",
    "Data privacy is enforced in code. An employee can ONLY see their own salary and leave balance. Even if they try to query another employee's data, the system blocks it.",
    LIGHT_BLUE,
)

# ================================================================
# 9. FLOW 8: HR APPROVES
# ================================================================
pdf.section("11. Flow 8: HR Officer Approves a Ticket")
pdf.italic_body("Scenario: A salary ticket is pending. The HR Officer reviews and approves it.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "HR Officer sees pending tickets in dashboard or types: \"Show pending tickets\"",
    "HR Officer types: \"Approve HRT-xxx because salary adjustment verified\"",
    "Gemini classifies: intent = approve_ticket",
    "RBAC check: Is the user an HR Officer / Manager / Admin? YES -- proceed.",
    "Self-approval check: Is this the HR Officer's own ticket? NO -- proceed.",
    "Is the ticket in PENDING status? YES -- proceed.",
    "Ticket status changes to APPROVED",
    "Approval recorded in Approval table: who approved, when, reason, affects_pay flag",
    "Employee receives notification: \"Your ticket HRT-xxx has been approved by [HR Officer name]\"",
    "HR Officer sees: \"Ticket HRT-xxx approved. Employee notified.\"",
])

# ================================================================
# 10. FLOW 9: HR REJECTS
# ================================================================
pdf.add_page()
pdf.section("12. Flow 9: HR Officer Rejects a Ticket")
pdf.italic_body("Scenario: HR reviews a ticket and decides to reject it.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "HR Officer types: \"Reject HRT-xxx -- insufficient documentation\"",
    "RBAC check passes. Self-approval check passes.",
    "Ticket status changes to CLOSED",
    "Rejection recorded with reason in Approval table",
    "Employee receives notification: \"Your ticket was rejected: insufficient documentation\"",
    "IMPORTANT: The employee can CHALLENGE this rejection (see Flow 5)",
])

pdf.callout(
    "Client Takeaway",
    "Rejections are never final. The employee always has the right to challenge. A different human reviewer is assigned for the dispute.",
    LIGHT_YELLOW,
)

# ================================================================
# 11. FLOW 10: SEND BACK
# ================================================================
pdf.section("13. Flow 10: HR Officer Sends Back for More Info")
pdf.italic_body("Scenario: HR needs more information from the employee before making a decision.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "HR Officer types: \"Send back HRT-xxx -- need doctor's certificate\"",
    "Ticket status changes to OPEN (not closed -- stays active)",
    "Reason recorded in ticket history",
    "Employee receives notification: \"Your ticket needs more info: doctor's certificate\"",
    "Employee can respond or update their ticket",
])

# ================================================================
# 12. FLOW 11: REASSIGN
# ================================================================
pdf.section("14. Flow 11: HR Officer Reassigns a Ticket")
pdf.italic_body("Scenario: HR wants to hand off a ticket to a specific colleague.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "HR Officer types: \"Reassign HRT-xxx to E003\"",
    "RBAC check: Only HR Officers and Admins can reassign.",
    "System verifies employee E003 exists in the database.",
    "Ticket owner changes to E003.",
    "History updated with who reassigned and when.",
    "HR Officer sees: \"Reassigned to Priya (E003)\"",
])

# ================================================================
# 13. FLOW 12: ESCALATE
# ================================================================
pdf.add_page()
pdf.section("15. Flow 12: HR Officer Escalates Priority")
pdf.italic_body("Scenario: A ticket needs faster attention.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "HR Officer types: \"Escalate HRT-xxx\"",
    "Ticket priority bumps: medium -> urgent (or low -> high)",
    "SLA recalculated automatically (e.g., 24-hour resolution -> 4-hour resolution)",
    "History updated with escalation details",
])

# ================================================================
# 14. FLOW 13: MANAGER APPROVES
# ================================================================
pdf.section("16. Flow 13: Manager Approves Direct Report's Ticket")
pdf.italic_body("Scenario: A manager wants to approve a pending ticket from their team member.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "Manager types: \"Show pending tickets\"",
    "System shows ONLY: manager's own tickets + direct reports' tickets",
    "Manager CANNOT see tickets from other teams (RBAC enforced)",
    "Manager types: \"Approve HRT-001\"",
    "Same approval flow as HR Officer (Flow 8)",
    "Self-approval block still applies -- manager cannot approve their own ticket",
    "Employee is notified of the approval",
])

pdf.callout(
    "Client Takeaway",
    "Managers have a limited view -- only their own team. They cannot browse all employees or approve tickets outside their reporting line.",
    LIGHT_BLUE,
)

# ================================================================
# 17. FLOW 14: PAYROLL OFFICER APPROVES
# ================================================================
pdf.section("17. Flow 14: Payroll Officer Approves a Salary Ticket")
pdf.italic_body("Scenario: An employee raised a salary concern. The system routed it to the Payroll Officer in the employee's country.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "David (E004, India) raises: \"My salary seems incorrect this month\"",
    "System routes to PAY002 Ravi Patel (India payroll) -- country match",
    "Ravi logs in and sees the ticket assigned to him in his dashboard",
    "Ravi types: \"Approve HRT-xxx -- verified, bonus was delayed to next cycle\"",
    "RBAC check: Payroll Officer can approve salary tickets -- YES",
    "Self-approval check: Is it Ravi's own ticket? NO -- proceed",
    "Ticket approved. David gets notification with Ravi's explanation.",
])
pdf.ln(1)
pdf.bold_body("What if Ravi doesn't act?")
pdf.numbered([
    "After 4 hours, system escalates: payroll_officer -> hr_officer",
    "Ticket reassigned to HR002 Ian (India HR) or any available HR officer",
    "Ian can now approve/reject the salary ticket",
])

pdf.callout(
    "Client Takeaway",
    "Salary tickets go to Payroll -- not HR. The payroll team has the financial context to review pay discrepancies. HR only gets involved as a backup if Payroll doesn't respond.",
    LIGHT_GREEN,
)

# ================================================================
# 18. FLOW 15: SELF-APPROVAL BLOCK
# ================================================================
pdf.section("18. Flow 15: Self-Approval Block")
pdf.italic_body("Scenario: An HR Officer raises their own salary ticket and tries to approve it themselves.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "HR Officer raises a salary ticket (processed normally, status: PENDING)",
    "HR Officer types: \"Approve HRT-xxx\" (their OWN ticket)",
    "System checks: Is the approver the same person as the ticket owner?",
    "BLOCKED. Response: \"You cannot approve your own ticket (AR1 -- self-approval blocked)\"",
    "A DIFFERENT HR Officer or Admin must approve it.",
    "This applies to ALL roles: Managers, HR Officers, Payroll Officers, Admins",
])

pdf.callout(
    "Client Takeaway",
    "Nobody can approve their own request -- not even a system admin. This is enforced in code (not by a prompt), so it cannot be bypassed.",
    LIGHT_RED,
)

# ================================================================
# 16. FLOW 15: STALE ESCALATION
# ================================================================
pdf.add_page()
pdf.section("19. Flow 16: Stale Approval Auto-Escalation (Role-Based)")
pdf.italic_body("Scenario: A ticket has been waiting for approval for more than 4 hours. The assigned approver hasn't acted.", DARK)
pdf.ln(2)

pdf.bold_body("What happens automatically:")
pdf.numbered([
    "System periodically checks for PENDING tickets older than 4 hours",
    "Ticket HRT-xxx was assigned to M001 (manager) but M001 hasn't acted in 5 hours",
    "System looks up M001's role (manager) and follows the escalation chain:",
    "    - Manager -> HR Officer (next level up)",
    "System finds an HR Officer, preferring the same country as the employee",
    "Ticket is reassigned to the backup (e.g., HR003 Sarah Turner, US HR)",
    "Backup receives notification: \"Ticket HRT-xxx escalated to you after 4h without action\"",
    "History updated with who it escalated from and to, with reason",
    "If HR Officer also doesn't act -> escalates to Admin (final level)",
])

pdf.callout(
    "Client Takeaway",
    "Escalation follows the role chain, not a hardcoded person. Manager -> HR Officer -> Admin. Each level gets 4 hours before it moves up. No ticket ever gets stuck.",
    LIGHT_GREEN,
)

# ================================================================
# 17. FLOW 16: ADMIN TELEMETRY
# ================================================================
pdf.section("20. Flow 17: Admin Views Telemetry & Agent Activity")
pdf.italic_body("Scenario: An admin wants to see how the AI system is performing.", DARK)
pdf.ln(2)

pdf.bold_body("What the admin sees:")
pdf.bullet([
    "Total LLM calls and token usage (e.g., 250 calls, 45,000 tokens today)",
    "Total cost (e.g., $0.03 for all AI calls today)",
    "Cache hit rate (e.g., 78% of queries served from cache -- no AI call needed)",
    "Agent call distribution (which agents are busiest)",
    "Average response latency (e.g., 340ms per AI call)",
    "Security hook activity (how many requests were blocked by permission checks)",
    "Recent errors and failure alerts",
    "Per-ticket agent audit trail: which agents ran, what they found, how long they took",
])
pdf.ln(1)
pdf.bold_body("Agent activity for a specific ticket:")
pdf.numbered([
    "Admin types: \"Show agent activity for HRT-xxx\"",
    "System shows: ticket_triage -> classify, policy_knowledge -> search, hr_resolution -> resolve, quality_validation -> pass, synthesize -> combined",
    "Each entry includes timestamp, actor, action, and details",
])

pdf.callout(
    "Client Takeaway",
    "Full transparency. Admins can see exactly which AI agents ran, what they decided, how much it cost, and whether anything went wrong -- for every single ticket.",
    LIGHT_BLUE,
)

# ================================================================
# 18. FLOW 17: DRY RUN
# ================================================================
pdf.add_page()
pdf.section("21. Flow 18: Dry-Run (Preview Without Changes)")
pdf.italic_body("Scenario: An admin wants to see what the system WOULD do with a ticket, without actually doing it.", DARK)
pdf.ln(2)

pdf.bold_body("Step-by-step:")
pdf.numbered([
    "Admin triggers dry-run for ticket HRT-xxx",
    "System simulates the full workflow WITHOUT changing any records",
    "Result shows:",
    "    - Which agents would be invoked (e.g., triage, policy_knowledge, hr_resolution)",
    "    - Which agents would be allowed vs. blocked by permission hooks",
    "    - Whether approval would be required",
    "    - Estimated number of workflow steps",
    "    - Confirmation: \"No records changed\"",
])

pdf.callout(
    "Client Takeaway",
    "Admins can preview what the AI would do BEFORE it runs. Zero risk. This is useful for testing new ticket categories or debugging issues.",
    LIGHT_GREEN,
)

# ================================================================
# 19. ROLE PERMISSION MATRIX
# ================================================================
pdf.section("22. Complete Role Permission Matrix")
pdf.body("This table shows exactly what each role can and cannot do:")
pdf.table(
    ["Action", "Employee", "Manager", "HR Officer", "Payroll", "Admin"],
    [
        ["Raise ticket", "Yes", "Yes", "Yes", "Yes", "Yes"],
        ["Check own status", "Yes", "Yes", "Yes", "Yes", "Yes"],
        ["Ask policy question", "Yes", "Yes", "Yes", "Yes", "Yes"],
        ["Check leave balance", "Own only", "Own only", "All", "Own only", "All"],
        ["Check payroll", "Own only", "Own only", "All", "All", "All"],
        ["List tickets", "Own only", "Own+reports", "All", "All", "All"],
        ["Approve / Reject", "No", "Reports", "All", "Salary", "All"],
        ["Send back", "No", "Reports", "All", "Salary", "All"],
        ["Close ticket", "No", "No", "Yes", "No", "Yes"],
        ["Reopen ticket", "Own only", "Own only", "All", "All", "All"],
        ["Escalate priority", "Own only", "Yes", "Yes", "Yes", "Yes"],
        ["Reassign", "No", "No", "Yes", "No", "Yes"],
        ["Challenge decision", "Own only", "Own only", "Own only", "Own only", "Own only"],
        ["Request human", "Yes", "Yes", "Yes", "Yes", "Yes"],
        ["View telemetry", "No", "No", "Yes", "No", "Yes"],
        ["Dry-run", "No", "No", "Yes", "No", "Yes"],
    ],
    [38, 25, 27, 30, 25, 25],
)

# ================================================================
# 23. ROUTING EXAMPLES
# ================================================================
pdf.add_page()
pdf.section("23. Routing Examples -- Every Category, Every Country")
pdf.body("This table shows exactly who gets assigned for every combination of ticket category and employee country:")

pdf.table(
    ["Employee", "Country", "Category", "Assigned To", "Role"],
    [
        ["E001 Alice", "US", "Leave", "M001 Frank", "Manager (her manager)"],
        ["E001 Alice", "US", "Salary", "PAY001 James*", "Payroll (UK fallback)"],
        ["E001 Alice", "US", "Leaving", "HR003 Sarah", "HR Officer (US)"],
        ["E001 Alice", "US", "Access", "M001 Frank", "Manager (her manager)"],
        ["E002 Bob", "US", "Leave", "M001 Frank", "Manager (his manager)"],
        ["E004 David", "India", "Salary", "PAY002 Ravi", "Payroll (India)"],
        ["E004 David", "India", "Leaving", "HR002 Ian", "HR Officer (India)"],
        ["E004 David", "India", "Workplace", "HR002 Ian", "HR Officer (India)"],
        ["E005 Emma", "India", "Leave", "M002 Grace", "Manager (her manager)"],
        ["E003 Carol", "UK", "Leaving", "HR001 Hannah", "HR (diff person, UK)"],
        ["HR001 Hannah", "UK", "Salary", "PAY001 James", "Payroll (UK)"],
        ["Any", "Any", "Policy", "-- None --", "Auto-resolved by AI"],
    ],
    [28, 16, 24, 32, 42],
)
pdf.body("* US has no payroll officer, so the system falls back to the nearest available payroll officer in another country.")

pdf.callout(
    "Key Insight",
    "Manager assignments use the reporting relationship (manager_id). HR/Payroll assignments use country matching + workload balancing. Self-approval is always blocked.",
    LIGHT_BLUE,
)

# ================================================================
# 24. AUTO VS HUMAN
# ================================================================
pdf.add_page()
pdf.section("24. Auto-Resolved vs. Human-Required Scenarios")
pdf.body("Not everything needs a human. Here's what the system handles automatically and what always requires a person:")

pdf.section("Fully Automated (AI resolves, no human needed):", 2)
pdf.bullet([
    "Leave requests (low or medium priority) -- policy lookup + balance check",
    "Policy questions -- answered directly from the policy database",
    "Leave balance checks -- simple database lookup",
    "Payroll info checks -- simple database lookup",
    "General HR questions -- AI answers from knowledge base",
    "Ticket status checks -- database lookup",
    "Ticket listing -- database query with RBAC filter",
])

pdf.section("Always Requires Human Approval:", 2)
pdf.bullet([
    "Salary concerns (high/urgent priority) -- pay changes must have human sign-off",
    "Leaving / offboarding requests -- employment changes are too critical for AI alone",
    "Workplace concerns -- sensitive personal matters need human handling",
    "Harassment reports -- bypasses ALL AI, goes straight to HR person",
    "Any employee challenge -- a human reviewer is automatically assigned",
    "Stale approvals (>4 hours) -- auto-escalated to backup human approver",
])

pdf.callout(
    "Client Takeaway",
    "The system automates what's safe to automate and always involves humans for what matters. No pay changes, no employment decisions, and no sensitive matters are ever handled by AI alone.",
    LIGHT_GREEN,
)

# ================================================================
# 21. SAFETY GUARANTEES
# ================================================================
pdf.section("25. Safety Guarantees")
pdf.body("These are the promises HireDesk makes to every user and every organization:")

pdf.table(
    ["#", "Guarantee", "How It's Enforced"],
    [
        ["1", "Pay changes need human approval", "Code-enforced rule, not a prompt"],
        ["2", "Nobody approves their own request", "Self-approval block checked in code (AR1)"],
        ["3", "You can only see your own data", "RBAC + PreToolUse hook per request"],
        ["4", "Employee can always reach a person", "escalate_human intent, always available"],
        ["5", "Employee can challenge any decision", "Challenge mechanism with human reviewer"],
        ["6", "AI never promises salary/promotion", "Forbidden promise scan on every response"],
        ["7", "Every action is logged", "Immutable audit_log table, every step recorded"],
        ["8", "Tickets can't get stuck", "4-hour backup approver auto-escalation"],
        ["9", "Input is always sanitized", "Injection detection before any processing"],
        ["10", "Personal data is masked in logs", "PII masking (SSN, cards, emails, names)"],
    ],
    [10, 55, 115],
)

pdf.ln(5)
pdf.callout(
    "Summary for the Client",
    "HireDesk automates 70%+ of routine HR requests in seconds. For everything else -- pay, employment, sensitive matters -- a human always decides. Every action is auditable, every decision is challengeable, and every employee can reach a person.",
    LIGHT_GREEN,
)

pdf.output(OUT)
print(f"PDF saved: {OUT}")
