#!/usr/bin/env python3
"""
HireDesk MCP Server — Model Context Protocol over stdio (JSON-RPC 2.0).

Implements the MCP specification: initialize, tools/list, tools/call.
Run: python mcp/mcp_stdio.py
Client sends JSON-RPC requests on stdin, server replies on stdout.

Tools provided:
  - policy_search: search HR policies by query, country, category
  - leave_balance: get an employee's leave balance
  - payroll_lookup: get payroll info (own data only)
  - case_create: create a new HR ticket
  - case_search: search tickets by keyword, category, status
"""
import sys
import os
import json
import uuid
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.database import SessionLocal, AuditLog
from src.DatabaseModels import Ticket, Employee, Policy, LeaveBalance, PayrollRecord

SERVER_NAME = "hiredesk-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"

# ── Auth context (set via initialize params or environment) ──

_auth = {"employee_id": None, "role": "employee"}


def _set_auth(employee_id: str, role: str = "employee"):
    # Sets the authentication context for the current MCP session
    _auth["employee_id"] = employee_id
    _auth["role"] = role


# ── Tool definitions (MCP schema) ──

TOOLS = [
    {
        "name": "policy_search",
        "description": "Search approved HR policies by keyword, country, and category. Returns matching policy excerpts with citations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keywords"},
                "country": {"type": "string", "description": "Country filter: US, UK, India, or all", "default": "all"},
                "category": {"type": "string", "description": "Policy category: leave, salary, remote_work, or all", "default": "all"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "leave_balance",
        "description": "Get an employee's leave balance (annual and sick). Employees can only view their own balance unless they are HR or admin.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string", "description": "Employee ID to look up"},
            },
            "required": ["employee_id"],
        },
    },
    {
        "name": "payroll_lookup",
        "description": "Get payroll information for an employee. Employees can only access their own payroll data. Bank details are never returned.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string", "description": "Employee ID to look up"},
            },
            "required": ["employee_id"],
        },
    },
    {
        "name": "case_create",
        "description": "Create a new HR support ticket.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string", "description": "Employee raising the ticket"},
                "category": {
                    "type": "string",
                    "description": "Ticket category",
                    "enum": ["salary", "leave", "policy", "policy_question", "joining", "leaving", "access", "workplace_concern"],
                },
                "priority": {"type": "string", "description": "Priority level", "enum": ["low", "medium", "high", "urgent"], "default": "medium"},
                "channel": {"type": "string", "description": "Channel", "enum": ["web", "chat", "email"], "default": "web"},
                "subject": {"type": "string", "description": "Ticket subject"},
                "description": {"type": "string", "description": "Detailed description"},
            },
            "required": ["employee_id", "category", "subject"],
        },
    },
    {
        "name": "case_search",
        "description": "Search HR tickets by keyword, category, or status. Results are filtered by the caller's access rights.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "Search keyword (matches subject and description)", "default": ""},
                "category": {"type": "string", "description": "Filter by category, or 'all'", "default": "all"},
                "status": {"type": "string", "description": "Filter by status, or 'all'", "default": "all"},
            },
        },
    },
]


# ── Tool implementations ──

def tool_policy_search(args: dict) -> dict:
    # Searches HR policies by keyword with optional country and category filters
    query = args.get("query", "")
    country = args.get("country", "all")
    category = args.get("category", "all")

    db = SessionLocal()
    try:
        q = db.query(Policy)
        if country != "all":
            q = q.filter(Policy.country.in_([country, "all"]))
        if category != "all":
            q = q.filter(Policy.category == category)
        all_policies = q.all()

        keywords = set(query.lower().split())
        matched = []
        for p in all_policies:
            searchable = (p.title + " " + p.body).lower()
            score = sum(1 for kw in keywords if kw in searchable)
            if score > 0:
                matched.append((score, p))

        matched.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, p in matched[:5]:
            results.append({
                "policy_id": p.id,
                "title": p.title,
                "category": p.category,
                "country": p.country,
                "version": p.version,
                "effective_date": str(p.effective_date) if p.effective_date else None,
                "excerpt": p.body[:400] + "..." if len(p.body) > 400 else p.body,
                "relevance_score": score,
            })

        _audit(db, "mcp", "policy_search", f"query='{query}' country={country} cat={category} found={len(results)}")
        return {"policies": results, "total": len(results)}
    finally:
        db.close()


def tool_leave_balance(args: dict) -> dict:
    # Returns an employee's leave balances with RBAC check for cross-employee access
    target_id = args.get("employee_id", "")
    caller_id = _auth["employee_id"]
    caller_role = _auth["role"]

    if caller_role in ("employee", "manager") and caller_id and caller_id != target_id:
        return {"error": "Access denied: employees can only view their own leave balance."}

    db = SessionLocal()
    try:
        balances = db.query(LeaveBalance).filter(LeaveBalance.employee_id == target_id).all()
        if not balances:
            return {"error": f"No leave balance records found for {target_id}"}

        result = []
        for b in balances:
            result.append({
                "leave_type": b.leave_type,
                "balance": b.balance,
                "used": b.used,
                "entitlement": b.entitlement,
                "year": b.year,
            })

        _audit(db, "mcp", "leave_balance", f"employee={target_id} caller={caller_id} types={len(result)}")
        return {"employee_id": target_id, "balances": result}
    finally:
        db.close()


def tool_payroll_lookup(args: dict) -> dict:
    # Retrieves payroll data for an employee, enforcing own-data-only access control
    target_id = args.get("employee_id", "")
    caller_id = _auth["employee_id"]
    caller_role = _auth["role"]

    if caller_id and caller_id != target_id and caller_role not in ("hr_officer", "payroll_officer", "admin"):
        _audit_no_db("payroll_lookup", f"ACCESS DENIED: {caller_id} tried to access {target_id}")
        return {"error": "Access denied: employees can only access their own payroll data."}

    db = SessionLocal()
    try:
        record = db.query(PayrollRecord).filter(PayrollRecord.employee_id == target_id).first()
        if not record:
            return {"error": f"No payroll record found for {target_id}"}

        _audit(db, "mcp", "payroll_lookup", f"employee={target_id} caller={caller_id}")
        return {
            "employee_id": target_id,
            "salary": record.salary,
            "currency": record.currency,
            "payment_date": str(record.payment_date) if record.payment_date else None,
        }
    finally:
        db.close()


def tool_case_create(args: dict) -> dict:
    # Creates a new HR ticket with the given category, priority, and description
    employee_id = args.get("employee_id", "")
    category = args.get("category", "")
    priority = args.get("priority", "medium")
    channel = args.get("channel", "web")
    subject = args.get("subject", "")
    description = args.get("description", "")

    if not employee_id or not category or not subject:
        return {"error": "Missing required fields: employee_id, category, subject"}

    valid_categories = {"salary", "leave", "policy", "policy_question", "joining", "leaving", "access", "workplace_concern"}
    if category not in valid_categories:
        return {"error": f"Invalid category '{category}'. Valid: {sorted(valid_categories)}"}

    case_id = f"HRT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    db = SessionLocal()
    try:
        ticket = Ticket(
            case_id=case_id,
            employee_id=employee_id,
            category=category,
            priority=priority,
            channel=channel,
            subject=subject,
            description=description,
            status="open",
            history=[{"action": "created", "channel": channel, "at": datetime.now(timezone.utc).isoformat()}],
        )
        db.add(ticket)
        _audit(db, "mcp", "case_create", f"case={case_id} emp={employee_id} cat={category}")
        db.commit()
        return {"case_id": case_id, "status": "open", "category": category, "priority": priority}
    finally:
        db.close()


def tool_case_search(args: dict) -> dict:
    # Searches tickets by keyword, category, and status, filtered by the caller's RBAC permissions
    keyword = args.get("keyword", "")
    category = args.get("category", "all")
    status = args.get("status", "all")

    caller_id = _auth["employee_id"]
    caller_role = _auth["role"]

    db = SessionLocal()
    try:
        q = db.query(Ticket)

        if caller_role == "employee" and caller_id:
            q = q.filter(Ticket.employee_id == caller_id)
        elif caller_role == "manager" and caller_id:
            managed = db.query(Employee.id).filter(Employee.manager_id == caller_id).all()
            managed_ids = [m[0] for m in managed] + [caller_id]
            q = q.filter(Ticket.employee_id.in_(managed_ids))

        if category != "all":
            q = q.filter(Ticket.category == category)
        if status != "all":
            q = q.filter(Ticket.status == status)

        tickets = q.order_by(Ticket.created_at.desc()).limit(50).all()

        if keyword:
            kw = keyword.lower()
            tickets = [t for t in tickets if kw in (t.subject or "").lower() or kw in (t.description or "").lower() or kw in (t.case_id or "").lower()]

        results = []
        for t in tickets[:20]:
            results.append({
                "case_id": t.case_id,
                "employee_id": t.employee_id,
                "category": t.category,
                "priority": t.priority,
                "status": t.status,
                "subject": t.subject,
                "channel": t.channel,
                "created_at": str(t.created_at) if t.created_at else None,
            })

        _audit(db, "mcp", "case_search", f"keyword='{keyword}' cat={category} status={status} found={len(results)}")
        return {"results": results, "total": len(results)}
    finally:
        db.close()


TOOL_DISPATCH = {
    "policy_search": tool_policy_search,
    "leave_balance": tool_leave_balance,
    "payroll_lookup": tool_payroll_lookup,
    "case_create": tool_case_create,
    "case_search": tool_case_search,
}


# ── Audit helpers ──

def _audit(db, step, action, details):
    # Adds an audit log entry for an MCP stdio operation to the given database session
    db.add(AuditLog(
        case_id="MCP",
        run_id="mcp-stdio",
        step=step,
        actor=_auth.get("employee_id") or "anonymous",
        action=action,
        details=details,
        timestamp=datetime.now(timezone.utc),
    ))


def _audit_no_db(action, details):
    # Writes an audit log entry using its own database session (for use outside existing transactions)
    try:
        db = SessionLocal()
        _audit(db, "mcp", action, details)
        db.commit()
        db.close()
    except Exception:
        pass


# ── MCP JSON-RPC 2.0 protocol handler ──

def handle_initialize(params: dict) -> dict:
    # Handles the MCP initialize request, sets auth context, and returns server capabilities
    client_info = params.get("clientInfo", {})
    auth_ctx = params.get("_meta", {})
    if "employee_id" in auth_ctx:
        _set_auth(auth_ctx["employee_id"], auth_ctx.get("role", "employee"))

    return {
        "protocolVersion": PROTOCOL_VERSION,
        "capabilities": {
            "tools": {"listChanged": False},
        },
        "serverInfo": {
            "name": SERVER_NAME,
            "version": SERVER_VERSION,
        },
    }


def handle_tools_list(params: dict) -> dict:
    # Returns the list of available MCP tools with their JSON schemas
    return {"tools": TOOLS}


def handle_tools_call(params: dict) -> dict:
    # Dispatches a tool call to the appropriate handler and returns the result as MCP content
    tool_name = params.get("name", "")
    arguments = params.get("arguments", {})

    if tool_name not in TOOL_DISPATCH:
        return {
            "content": [{"type": "text", "text": json.dumps({"error": f"Unknown tool: {tool_name}"})}],
            "isError": True,
        }

    try:
        result = TOOL_DISPATCH[tool_name](arguments)
        is_error = "error" in result and isinstance(result.get("error"), str)
        return {
            "content": [{"type": "text", "text": json.dumps(result, default=str)}],
            "isError": is_error,
        }
    except Exception as e:
        return {
            "content": [{"type": "text", "text": json.dumps({"error": str(e)})}],
            "isError": True,
        }


HANDLERS = {
    "initialize": handle_initialize,
    "tools/list": handle_tools_list,
    "tools/call": handle_tools_call,
}


def handle_request(request: dict) -> dict | None:
    # Routes a JSON-RPC 2.0 request to the appropriate MCP method handler
    method = request.get("method", "")
    params = request.get("params", {})
    req_id = request.get("id")

    if method == "notifications/initialized":
        return None

    if method in HANDLERS:
        result = HANDLERS[method](params)
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    if method.startswith("notifications/"):
        return None

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


# ── Stdio transport ──

def run_stdio():
    # Main loop: reads JSON-RPC 2.0 requests from stdin line by line and writes responses to stdout
    """Read JSON-RPC messages from stdin, write responses to stdout."""
    _log("HireDesk MCP server starting on stdio")

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
            _send(response)
            continue

        if isinstance(request, list):
            responses = []
            for req in request:
                resp = handle_request(req)
                if resp is not None:
                    responses.append(resp)
            if responses:
                _send(responses)
        else:
            response = handle_request(request)
            if response is not None:
                _send(response)


def _send(obj):
    # Writes a JSON-RPC response object to stdout and flushes the stream
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def _log(msg):
    # Writes a debug log message to stderr (not visible to MCP clients)
    sys.stderr.write(f"[MCP] {msg}\n")
    sys.stderr.flush()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        print("Running MCP self-test...")
        init_resp = handle_request({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"clientInfo": {"name": "test"}, "_meta": {"employee_id": "EMP001", "role": "employee"}},
        })
        print(f"Initialize: {json.dumps(init_resp, indent=2)}")

        tools_resp = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        tools = tools_resp["result"]["tools"]
        print(f"Tools available: {[t['name'] for t in tools]}")

        search_resp = handle_request({
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "policy_search", "arguments": {"query": "annual leave", "country": "US"}},
        })
        print(f"Policy search: {search_resp['result']['content'][0]['text'][:200]}")

        leave_resp = handle_request({
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "leave_balance", "arguments": {"employee_id": "EMP001"}},
        })
        print(f"Leave balance: {leave_resp['result']['content'][0]['text'][:200]}")

        denied_resp = handle_request({
            "jsonrpc": "2.0", "id": 5, "method": "tools/call",
            "params": {"name": "payroll_lookup", "arguments": {"employee_id": "EMP002"}},
        })
        print(f"Payroll cross-access: {denied_resp['result']['content'][0]['text'][:200]}")

        print("\nSelf-test complete.")
    else:
        run_stdio()
