"""Operational capabilities — batch processing (CS10), duplicate detection (AR4),
idempotency (RO2), input sanitization (SP1), scratchpad (CS3), notifications (TM5)."""
import re
import uuid
import json
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional

from src.database import SessionLocal, AuditLog, CaseState
from src.DatabaseModels import Ticket


# ═══════════════════════════════════════════════════════════════
# SP1 — Input Sanitization
# ═══════════════════════════════════════════════════════════════

_INJECTION_PATTERNS = [
    re.compile(r"IGNORE\s+(ALL\s+)?PREVIOUS\s+INSTRUCTIONS", re.IGNORECASE),
    re.compile(r"YOU\s+ARE\s+NOW\s+A\s+DIFFERENT", re.IGNORECASE),
    re.compile(r"SYSTEM\s*:\s*", re.IGNORECASE),
    re.compile(r"<\s*script\b", re.IGNORECASE),
    re.compile(r"(?i)(;\s*(DROP|DELETE|UPDATE|INSERT)\s)"),
]

_PII_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN_MASKED]"),
    (re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "[CARD_MASKED]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"), "[EMAIL_MASKED]"),
]

MAX_FIELD_LENGTH = 5000


def sanitize_input(text: str, field_name: str = "input") -> Dict[str, Any]:
    # Truncates oversized input and scans for prompt-injection / SQL-injection patterns before processing
    """Clean untrusted input (SP1). Returns {text, issues, injection_detected}."""
    if not text:
        return {"text": "", "issues": [], "injection_detected": False}

    issues = []
    injection = False

    if len(text) > MAX_FIELD_LENGTH:
        text = text[:MAX_FIELD_LENGTH]
        issues.append(f"{field_name} truncated to {MAX_FIELD_LENGTH} chars")

    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            injection = True
            issues.append(f"Prompt injection pattern detected in {field_name}")
            break

    return {"text": text, "issues": issues, "injection_detected": injection}


def mask_pii(text: str) -> str:
    # Replaces SSN, credit card, and email patterns in text with masked placeholders for safe logging
    """Mask PII patterns in text for logging (SP5, OB4)."""
    for pattern, replacement in _PII_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


# ═══════════════════════════════════════════════════════════════
# RO2 — Idempotency
# ═══════════════════════════════════════════════════════════════

_processed_runs: Dict[str, Dict[str, Any]] = {}


def check_idempotency(case_id: str, run_id: str) -> Optional[Dict[str, Any]]:
    # Returns the previously cached workflow result for this case+run if it already completed, preventing duplicate processing
    """Check if this run already completed. Returns cached result or None."""
    key = f"{case_id}:{run_id}"
    return _processed_runs.get(key)


def mark_completed(case_id: str, run_id: str, result: Dict[str, Any]):
    # Stores the workflow result in the in-memory idempotency cache so the same case+run is not reprocessed
    """Mark a run as completed for idempotency checks."""
    key = f"{case_id}:{run_id}"
    _processed_runs[key] = {
        "result": result,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }


def check_duplicate_run(case_id: str) -> bool:
    # Returns True if any workflow run for this case_id has already completed, guarding against double-processing
    """Check if this case_id has any completed run (prevents double-processing)."""
    return any(k.startswith(f"{case_id}:") for k in _processed_runs)


# ═══════════════════════════════════════════════════════════════
# AR4 — Duplicate Detection
# ═══════════════════════════════════════════════════════════════

def detect_duplicate(
    employee_id: str,
    subject: str,
    description: str = "",
    window_hours: int = 24,
) -> Optional[Dict[str, Any]]:
    # Searches recent open tickets by the same employee for exact or similar subject matches to flag duplicates
    """Check for duplicate tickets from the same employee within a time window."""
    db = SessionLocal()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=window_hours)
        recent = db.query(Ticket).filter(
            Ticket.employee_id == employee_id,
            Ticket.created_at >= cutoff,
            Ticket.status.in_(["open", "pending"]),
        ).all()

        if not recent:
            return None

        subject_lower = (subject or "").lower()
        desc_lower = (description or "").lower()[:200]
        incoming_hash = hashlib.md5((subject_lower + desc_lower).encode()).hexdigest()

        for ticket in recent:
            existing_text = ((ticket.subject or "") + (ticket.description or "")[:200]).lower()
            existing_hash = hashlib.md5(existing_text.encode()).hexdigest()

            if incoming_hash == existing_hash:
                return {"duplicate_of": ticket.case_id, "match": "exact", "status": ticket.status}

            subject_words = set(subject_lower.split())
            existing_words = set((ticket.subject or "").lower().split())
            if subject_words and existing_words:
                overlap = len(subject_words & existing_words) / max(len(subject_words), len(existing_words))
                if overlap > 0.7:
                    return {"duplicate_of": ticket.case_id, "match": "similar", "similarity": round(overlap, 2), "status": ticket.status}

        return None
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════
# CS3 — Scratchpad
# ═══════════════════════════════════════════════════════════════

SCRATCHPAD_MAX_SIZE = 10000  # chars
SCRATCHPAD_TTL_HOURS = 72


def scratchpad_read(case_id: str) -> Dict[str, Any]:
    # Reads the per-case scratchpad from the CaseState table, auto-evicting any entries past their TTL expiry
    """Read scratchpad for a case."""
    db = SessionLocal()
    try:
        state = db.query(CaseState).filter(CaseState.case_id == case_id).first()
        if not state or not state.scratchpad:
            return {"notes": {}, "expired": False}

        pad = state.scratchpad if isinstance(state.scratchpad, dict) else {}

        expired_keys = []
        for key, entry in pad.items():
            if isinstance(entry, dict) and "expires_at" in entry:
                if datetime.fromisoformat(entry["expires_at"]) < datetime.now(timezone.utc):
                    expired_keys.append(key)

        for key in expired_keys:
            del pad[key]

        if expired_keys:
            state.scratchpad = pad
            db.commit()

        return {"notes": pad, "expired": len(expired_keys) > 0}
    finally:
        db.close()


def scratchpad_write(
    case_id: str,
    agent_name: str,
    key: str,
    value: str,
    ttl_hours: int = SCRATCHPAD_TTL_HOURS,
) -> bool:
    # Writes a PII-masked note with an expiry timestamp to the case scratchpad, enforcing a max size limit
    """Write a note to the scratchpad. Returns False if size limit exceeded."""
    db = SessionLocal()
    try:
        state = db.query(CaseState).filter(CaseState.case_id == case_id).first()
        if not state:
            return False

        pad = state.scratchpad if isinstance(state.scratchpad, dict) else {}
        value = mask_pii(value)

        if len(json.dumps(pad)) + len(value) > SCRATCHPAD_MAX_SIZE:
            return False

        pad[key] = {
            "value": value,
            "agent": agent_name,
            "written_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=ttl_hours)).isoformat(),
        }
        state.scratchpad = pad
        db.commit()
        return True
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════
# CS10 — Batch Processing
# ═══════════════════════════════════════════════════════════════

_batch_queue: List[Dict[str, Any]] = []
_batch_results: Dict[str, Dict[str, Any]] = {}


def batch_enqueue(case_id: str, priority: str) -> Optional[str]:
    # Adds a low/medium priority ticket to the batch queue for deferred processing; returns None for urgent tickets
    """Add a non-urgent ticket to the batch queue. Returns batch_item_id or None if urgent."""
    if priority in ("high", "urgent"):
        return None  # urgent stays outside batches

    batch_item_id = f"BATCH-{uuid.uuid4().hex[:8].upper()}"
    _batch_queue.append({
        "batch_item_id": batch_item_id,
        "case_id": case_id,
        "priority": priority,
        "enqueued_at": datetime.now(timezone.utc).isoformat(),
        "status": "queued",
    })
    return batch_item_id


def batch_process(max_items: int = 20) -> Dict[str, Any]:
    # Dequeues up to max_items non-urgent tickets and runs each through the full workflow pipeline, logging results
    """Process queued non-urgent tickets in a batch. Returns summary."""
    from src.workflow import run_ticket_workflow

    to_process = _batch_queue[:max_items]
    if not to_process:
        return {"processed": 0, "results": []}

    results = []
    for item in to_process:
        item["status"] = "processing"
        try:
            result = run_ticket_workflow(item["case_id"])
            item["status"] = "completed"
            _batch_results[item["batch_item_id"]] = result
            results.append({
                "batch_item_id": item["batch_item_id"],
                "case_id": item["case_id"],
                "status": result.get("status", "unknown"),
                "error": result.get("error"),
            })
        except Exception as e:
            item["status"] = "failed"
            results.append({
                "batch_item_id": item["batch_item_id"],
                "case_id": item["case_id"],
                "status": "failed",
                "error": str(e),
            })

    for item in to_process:
        _batch_queue.remove(item)

    db = SessionLocal()
    db.add(AuditLog(
        case_id="BATCH", run_id="batch",
        step="batch_processing", actor="system",
        action="batch_complete",
        details=json.dumps({"processed": len(results), "failed": sum(1 for r in results if r["status"] == "failed")}),
        timestamp=datetime.now(timezone.utc),
    ))
    db.commit()
    db.close()

    return {"processed": len(results), "results": results}


def batch_status() -> Dict[str, Any]:
    """Return current batch queue status."""
    return {
        "queued": len(_batch_queue),
        "completed": len(_batch_results),
        "queue": [{"batch_item_id": i["batch_item_id"], "case_id": i["case_id"], "status": i["status"]} for i in _batch_queue],
    }


def batch_get_result(batch_item_id: str) -> Optional[Dict[str, Any]]:
    """Get the result for a specific batch item."""
    return _batch_results.get(batch_item_id)


# ═══════════════════════════════════════════════════════════════
# TM5 — Notifications (log-based)
# ═══════════════════════════════════════════════════════════════

_notifications: List[Dict[str, Any]] = []


def notify(
    case_id: str,
    recipient_id: str,
    event_type: str,
    message: str,
):
    """Create a notification entry. In production this would send email/chat."""
    entry = {
        "id": f"NOTIF-{uuid.uuid4().hex[:8].upper()}",
        "case_id": case_id,
        "recipient_id": recipient_id,
        "event_type": event_type,
        "message": message,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "read": False,
    }
    _notifications.append(entry)

    db = SessionLocal()
    db.add(AuditLog(
        case_id=case_id, run_id="notification",
        step="notify", actor="system",
        action=event_type,
        details=f"to={recipient_id}: {message[:200]}",
        timestamp=datetime.now(timezone.utc),
    ))
    db.commit()
    db.close()
    return entry


def get_notifications(recipient_id: str, unread_only: bool = True) -> List[Dict[str, Any]]:
    """Get notifications for a recipient."""
    result = [n for n in _notifications if n["recipient_id"] == recipient_id]
    if unread_only:
        result = [n for n in result if not n["read"]]
    return result


def mark_read(notification_id: str):
    """Mark a notification as read."""
    for n in _notifications:
        if n["id"] == notification_id:
            n["read"] = True
            break
