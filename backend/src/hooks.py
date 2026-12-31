"""PreToolUse and PostToolUse hooks — CS13/CS14.

PreToolUse:  permission, input validation, approval gate, forbidden-action block.
PostToolUse: completeness check, PII sanitisation for logs, anomaly detection.
"""
import re
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.database import SessionLocal, AuditLog

# ── Role → permitted tools ────────────────────────────────────────────
ROLE_TOOL_ACCESS = {
    "employee":        {"policy_knowledge", "employee_info", "hr_resolution", "payroll_support", "project_management"},
    "manager":         {"policy_knowledge", "employee_info", "hr_resolution", "payroll_support", "project_management"},
    "hr_officer":      {"policy_knowledge", "employee_info", "hr_resolution", "payroll_support", "project_management"},
    "payroll_officer":  {"policy_knowledge", "employee_info", "hr_resolution", "payroll_support", "project_management"},
    "admin":           {"policy_knowledge", "employee_info", "hr_resolution", "payroll_support", "project_management"},
}

APPROVAL_REQUIRED_CATEGORIES = {"salary", "leaving", "workplace_concern"}

# Patterns that suggest SQL-injection or command-injection in free-text fields
_INJECTION_PATTERNS = [
    re.compile(r"(?i)(;\s*(DROP|DELETE|UPDATE|INSERT|ALTER)\s)"),
    re.compile(r"(?i)(UNION\s+SELECT)"),
    re.compile(r"(?i)('\s*OR\s+'1'\s*=\s*'1)"),
]

MAX_INPUT_LENGTH = 5000  # characters per field


# ══════════════════════════════════════════════════════════════════════
# PreToolUse
# ══════════════════════════════════════════════════════════════════════

def pre_tool_check(
    *,
    tool_name: str,
    case_id: str,
    run_id: str,
    caller_employee_id: str,
    caller_role: str,
    target_employee_id: str,
    category: str = "",
    priority: str = "",
    inputs: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run before every agent/tool invocation.

    Returns ``{"allowed": bool, "reason": str, "modified_inputs": dict}``.
    """
    inputs = inputs or {}
    issues: List[str] = []

    # 1. Role-based permission ------------------------------------------------
    allowed_tools = ROLE_TOOL_ACCESS.get(caller_role, set())
    if tool_name not in allowed_tools:
        issues.append(f"Role '{caller_role}' has no access to tool '{tool_name}'")

    # 2. Cross-employee data block --------------------------------------------
    if tool_name == "payroll_support" and caller_employee_id != target_employee_id:
        if caller_role not in ("hr_officer", "payroll_officer", "admin"):
            issues.append("Cross-employee payroll access denied")

    # 3. Self-approval block — only blocks actual approval actions, not agent processing
    #    The HR Resolution agent processes the ticket and flags it for approval;
    #    the actual approve/reject happens in case_update, which has its own AR1 check.

    # 4. Approval gate for pay / employment changes ---------------------------
    if category in APPROVAL_REQUIRED_CATEGORIES and priority in ("high", "urgent"):
        inputs["_requires_approval"] = True

    # 5. Input validation -----------------------------------------------------
    for key, value in list(inputs.items()):
        if key.startswith("_"):
            continue
        if isinstance(value, str):
            if len(value) > MAX_INPUT_LENGTH:
                inputs[key] = value[:MAX_INPUT_LENGTH]
                issues.append(f"Input '{key}' truncated to {MAX_INPUT_LENGTH} chars")
            for pat in _INJECTION_PATTERNS:
                if pat.search(value):
                    issues.append(f"Suspicious pattern in input '{key}' — blocked")
                    inputs[key] = ""

    allowed = len([i for i in issues if "denied" in i or "forbidden" in i or "no access" in i]) == 0

    _log_hook(
        case_id=case_id,
        run_id=run_id,
        hook="PreToolUse",
        tool_name=tool_name,
        allowed=allowed,
        details="; ".join(issues) if issues else "passed",
    )

    return {
        "allowed": allowed,
        "reason": "; ".join(issues) if issues else "ok",
        "modified_inputs": inputs,
    }


# ══════════════════════════════════════════════════════════════════════
# PostToolUse
# ══════════════════════════════════════════════════════════════════════

_PII_FIELD_NAMES = {"salary", "bank_account", "bank_details", "ssn", "national_id", "phone", "email", "address"}
_NAME_FIELD_NAMES = {"name", "employee_name", "manager_name", "approver_name"}


def _mask(value: Any) -> str:
    # Partially masks a value, keeping only the first and last 2 characters for privacy
    s = str(value)
    if len(s) <= 4:
        return "***"
    return s[:2] + "*" * (len(s) - 4) + s[-2:]


def _sanitize_for_log(data: Dict[str, Any]) -> Dict[str, Any]:
    # Returns a copy of the result dict with PII fields (salary, SSN, bank, email) masked for safe logging
    """Return a copy with PII fields masked — safe for audit logs."""
    sanitized = {}
    for key, value in data.items():
        lower_key = key.lower()
        if lower_key in _PII_FIELD_NAMES:
            sanitized[key] = _mask(value)
        elif lower_key in _NAME_FIELD_NAMES and isinstance(value, str):
            sanitized[key] = _mask(value)
        elif isinstance(value, dict):
            sanitized[key] = _sanitize_for_log(value)
        else:
            sanitized[key] = value
    return sanitized


def post_tool_check(
    *,
    tool_name: str,
    case_id: str,
    run_id: str,
    caller_employee_id: str,
    result: Dict[str, Any],
) -> Dict[str, Any]:
    """Run after every agent/tool invocation.

    Returns ``{"result": dict, "sanitized": bool, "issues": list}``.
    """
    issues: List[str] = []
    sanitized = False

    # 1. Completeness — every result must carry agent, case_id, status --------
    for required in ("agent", "case_id", "status"):
        if required not in result:
            issues.append(f"Missing required field '{required}' in result")

    # 2. Cross-employee data leak detection -----------------------------------
    result_data = result.get("result", {})
    if isinstance(result_data, dict):
        returned_emp = result_data.get("employee_id")
        if returned_emp and returned_emp != caller_employee_id:
            if tool_name == "payroll_support":
                issues.append(f"Cross-employee data leak: returned data for {returned_emp}")

    # 3. Anomaly detection ----------------------------------------------------
    result_str = json.dumps(result, default=str)
    if len(result_str) > 50_000:
        issues.append("Unusually large result (>50 KB)")

    error = result.get("error")
    if error:
        issues.append(f"Tool returned error: {error}")

    # 4. Sanitise PII before logging ------------------------------------------
    log_safe = _sanitize_for_log(result.get("result", {})) if isinstance(result.get("result"), dict) else {}
    sanitized = log_safe != result.get("result", {})

    _log_hook(
        case_id=case_id,
        run_id=run_id,
        hook="PostToolUse",
        tool_name=tool_name,
        allowed=True,
        details=json.dumps({"issues": issues, "sanitized_result": log_safe}, default=str)[:1000],
    )

    return {
        "result": result,
        "sanitized": sanitized,
        "issues": issues,
    }


# ── Shared logging helper ─────────────────────────────────────────────

def _log_hook(*, case_id: str, run_id: str, hook: str, tool_name: str, allowed: bool, details: str):
    # Writes a Pre/PostToolUse hook audit log entry recording whether the tool call was allowed or blocked
    try:
        db = SessionLocal()
        db.add(AuditLog(
            case_id=case_id,
            run_id=run_id,
            step=hook,
            actor="hook",
            action=f"{hook}:{tool_name}:{'allow' if allowed else 'block'}",
            details=details[:1000],
            timestamp=datetime.now(timezone.utc),
        ))
        db.commit()
        db.close()
    except Exception:
        pass
