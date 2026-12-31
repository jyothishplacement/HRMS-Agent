"""Response cache for HireDesk — CS9.

Caches LLM responses and policy lookups to reduce tokens and latency.
- Policy answers: cached by (query_hash, country, category) with TTL
- Triage classifications: cached by (category, description_hash) with TTL
- Never caches: payroll data, employee PII, approval decisions
- Tracks hit/miss stats for observability
- Stale entries auto-evict on access
"""
import hashlib
import json
import time
from typing import Any, Dict, Optional
from datetime import datetime, timezone

from src.database import SessionLocal, AuditLog

# TTL in seconds per cache tier
TTL_POLICY = 3600       # 1 hour — policies change infrequently
TTL_TRIAGE = 1800       # 30 min — classification is stable for similar tickets
TTL_SYNTHESIS = 900     # 15 min — final responses vary more
TTL_HR_RESOLUTION = 900 # 15 min — leave balances included in key to detect changes
TTL_VALIDATION = 900    # 15 min — depends on agent result set
TTL_INTENT = 1800       # 30 min — same message from same role = same intent

# Categories that must NEVER be cached (private/sensitive data)
NEVER_CACHE = {"payroll_support", "employee_info"}

_cache: Dict[str, Dict[str, Any]] = {}

_stats = {
    "hits": 0,
    "misses": 0,
    "evictions": 0,
    "sets": 0,
    "blocked": 0,
}


def _hash_key(*parts) -> str:
    # Creates a 32-char SHA-256 hash from the given key parts for use as a cache key
    raw = "|".join(str(p) for p in parts)
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def cache_get(
    agent_name: str,
    *key_parts,
    case_id: str = "",
    run_id: str = "",
) -> Optional[Dict[str, Any]]:
    """Look up a cached result. Returns None on miss or stale entry."""
    if agent_name in NEVER_CACHE:
        _stats["blocked"] += 1
        return None

    key = _hash_key(agent_name, *key_parts)
    entry = _cache.get(key)

    if entry is None:
        _stats["misses"] += 1
        return None

    if time.time() > entry["expires_at"]:
        del _cache[key]
        _stats["evictions"] += 1
        _stats["misses"] += 1
        return None

    _stats["hits"] += 1
    entry["hit_count"] = entry.get("hit_count", 0) + 1

    if case_id:
        _log_cache_event(case_id, run_id, agent_name, "cache_hit", key)

    return entry["value"]


def cache_set(
    agent_name: str,
    value: Dict[str, Any],
    *key_parts,
    ttl: Optional[int] = None,
    case_id: str = "",
    run_id: str = "",
) -> bool:
    """Store a result in cache. Returns False if the agent is in NEVER_CACHE."""
    if agent_name in NEVER_CACHE:
        _stats["blocked"] += 1
        return False

    if ttl is None:
        if "policy" in agent_name:
            ttl = TTL_POLICY
        elif "triage" in agent_name:
            ttl = TTL_TRIAGE
        elif "hr_resolution" in agent_name:
            ttl = TTL_HR_RESOLUTION
        elif "validation" in agent_name:
            ttl = TTL_VALIDATION
        elif "intent" in agent_name or "bot_intent" in agent_name:
            ttl = TTL_INTENT
        else:
            ttl = TTL_SYNTHESIS

    key = _hash_key(agent_name, *key_parts)
    _cache[key] = {
        "value": value,
        "agent": agent_name,
        "created_at": time.time(),
        "expires_at": time.time() + ttl,
        "ttl": ttl,
        "hit_count": 0,
    }
    _stats["sets"] += 1

    if case_id:
        _log_cache_event(case_id, run_id, agent_name, "cache_set", key)

    return True


def cache_invalidate(agent_name: str = "", key_parts: tuple = ()) -> int:
    """Remove matching entries. No args = clear all. Returns count removed."""
    if not agent_name and not key_parts:
        count = len(_cache)
        _cache.clear()
        return count

    if key_parts:
        key = _hash_key(agent_name, *key_parts)
        if key in _cache:
            del _cache[key]
            return 1
        return 0

    to_remove = [k for k, v in _cache.items() if v.get("agent") == agent_name]
    for k in to_remove:
        del _cache[k]
    return len(to_remove)


def cache_stats() -> Dict[str, Any]:
    """Return cache statistics for observability (OB5, CS9)."""
    now = time.time()
    active = {k: v for k, v in _cache.items() if v["expires_at"] > now}
    stale = len(_cache) - len(active)

    total_requests = _stats["hits"] + _stats["misses"]
    hit_rate = (_stats["hits"] / total_requests * 100) if total_requests > 0 else 0.0

    by_agent = {}
    for entry in active.values():
        agent = entry.get("agent", "unknown")
        by_agent[agent] = by_agent.get(agent, 0) + 1

    return {
        "active_entries": len(active),
        "stale_entries": stale,
        "total_entries": len(_cache),
        "hits": _stats["hits"],
        "misses": _stats["misses"],
        "hit_rate_pct": round(hit_rate, 1),
        "evictions": _stats["evictions"],
        "sets": _stats["sets"],
        "blocked_sensitive": _stats["blocked"],
        "by_agent": by_agent,
        "ttl_config": {
            "policy": TTL_POLICY,
            "triage": TTL_TRIAGE,
            "synthesis": TTL_SYNTHESIS,
        },
        "never_cache": list(NEVER_CACHE),
    }


def _log_cache_event(case_id, run_id, agent_name, action, key):
    # Writes a cache hit/set event to the audit log for observability
    try:
        db = SessionLocal()
        db.add(AuditLog(
            case_id=case_id, run_id=run_id,
            step="cache", actor=agent_name,
            action=action, details=f"key={key}",
            timestamp=datetime.now(timezone.utc),
        ))
        db.commit()
        db.close()
    except Exception:
        pass
