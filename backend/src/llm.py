"""Shared Gemini LLM client with model routing, token tracking, and cost logging.
Uses google-genai SDK. Routes: flash→gemini-2.5-flash (high free-tier limit),
pro→gemini-2.5-flash, lite→gemini-2.5-flash-lite."""
import os
import json
import time
from typing import Optional
from datetime import datetime, timezone

from dotenv import load_dotenv
load_dotenv()

from google import genai
from google.genai import types

from src.database import SessionLocal, AuditLog

MODELS = {
    "flash": "gemini-3.5-flash-lite",
    "lite": "gemini-3.5-flash-lite",
    "pro": "gemini-3.5-flash-lite",
}

COST_PER_1K_INPUT = {
    "gemini-3.5-flash-lite": 0.000075,
}
COST_PER_1K_OUTPUT = {
    "gemini-3.5-flash-lite": 0.0003,
}

_client = None


def _get_client():
    # Initializes and returns a singleton Google Gemini API client using the GEMINI_API_KEY environment variable
    global _client
    if _client is None:
        key = os.getenv("GEMINI_API_KEY", "")
        if not key:
            raise RuntimeError("GEMINI_API_KEY not set in environment")
        _client = genai.Client(api_key=key)
    return _client


def call_gemini(
    prompt: str,
    *,
    model_tier: str = "flash",
    system_instruction: str = "",
    case_id: str = "",
    run_id: str = "",
    agent_name: str = "",
    temperature: float = 0.2,
    max_output_tokens: int = 1024,
) -> dict:
    # Sends a prompt to Google Gemini, tracks token usage and cost, logs the call, and returns the response with metadata
    """Call Gemini and return response with token/cost metadata.

    Args:
        prompt: The user/task prompt.
        model_tier: "flash" (capable), "lite" (cheap), or "pro" (alias for flash).
        system_instruction: System-level instructions for the model.
        case_id, run_id, agent_name: For audit logging.
        temperature: Sampling temperature.
        max_output_tokens: Max response length.

    Returns dict with text, model, token counts, cost_estimate, latency_ms, error.
    """
    client = _get_client()
    model_name = MODELS.get(model_tier, MODELS["flash"])

    config = types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_output_tokens,
    )
    if system_instruction:
        config.system_instruction = system_instruction

    start = time.perf_counter()
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=config,
        )
        latency_ms = int((time.perf_counter() - start) * 1000)

        text = response.text or ""

        usage = response.usage_metadata
        input_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
        output_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0
        total_tokens = input_tokens + output_tokens

        cost = (
            (input_tokens / 1000) * COST_PER_1K_INPUT.get(model_name, 0)
            + (output_tokens / 1000) * COST_PER_1K_OUTPUT.get(model_name, 0)
        )

        result = {
            "text": text,
            "model": model_name,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "cost_estimate": round(cost, 6),
            "latency_ms": latency_ms,
            "error": None,
        }

    except Exception as e:
        latency_ms = int((time.perf_counter() - start) * 1000)
        result = {
            "text": "",
            "model": model_name,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "cost_estimate": 0.0,
            "latency_ms": latency_ms,
            "error": str(e),
        }

    if case_id:
        _log_llm_call(case_id, run_id, agent_name, result)

    return result


def call_gemini_json(
    prompt: str,
    *,
    model_tier: str = "flash",
    system_instruction: str = "",
    case_id: str = "",
    run_id: str = "",
    agent_name: str = "",
    temperature: float = 0.1,
    max_output_tokens: int = 1024,
) -> dict:
    # Calls Gemini with a JSON-only instruction, strips markdown fences, and parses the response into a Python dict
    """Call Gemini and parse JSON from response. Returns parsed dict under 'parsed' key."""
    full_prompt = prompt + "\n\nRespond with valid JSON only, no markdown fences."

    result = call_gemini(
        full_prompt,
        model_tier=model_tier,
        system_instruction=system_instruction,
        case_id=case_id,
        run_id=run_id,
        agent_name=agent_name,
        temperature=temperature,
        max_output_tokens=max_output_tokens,
    )

    if result["error"]:
        result["parsed"] = None
        return result

    text = result["text"].strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines)

    try:
        result["parsed"] = json.loads(text)
    except json.JSONDecodeError:
        result["parsed"] = None
        result["error"] = f"JSON parse failed: {text[:200]}"

    return result


def _log_llm_call(case_id: str, run_id: str, agent_name: str, result: dict):
    # Writes an audit log entry recording the LLM call's model, tokens, cost, and latency for observability
    try:
        db = SessionLocal()
        db.add(AuditLog(
            case_id=case_id,
            run_id=run_id,
            step=agent_name or "llm",
            actor="gemini",
            action="llm_call",
            details=json.dumps({
                "model": result["model"],
                "input_tokens": result["input_tokens"],
                "output_tokens": result["output_tokens"],
                "cost": result["cost_estimate"],
                "latency_ms": result["latency_ms"],
                "error": result["error"],
            }),
            timestamp=datetime.now(timezone.utc),
        ))
        db.commit()
        db.close()
    except Exception:
        pass
