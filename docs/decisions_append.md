
## Token Budget and Cost Tracking (MT2, MT5)

### Decision
Every Gemini LLM call tracks input tokens, output tokens, cost estimate, and latency. Per-ticket token budget of 2,000 tokens enforced in `governance.py:check_token_budget()`. Daily budget of 100,000 tokens.

### Mechanism
1. `src/llm.py` logs every call to audit_log with model, tokens, cost, latency
2. `governance.py:check_token_budget()` checks per-ticket and daily limits
3. `governance.py:check_and_alert()` fires alerts on cost spikes, consecutive failures, or budget exceeded
4. All token data visible in Telemetry tab (admin/HR only)

## Scratchpad and Working Notes (CS3, SC1-SC2)

### Decision
TicketState.scratchpad field stores agent working notes. Access rules: only the creating agent can read/write; others need explicit handoff via workflow. Persisted in CaseHistory.state_snapshot for crash recovery (AG8).

### Implementation
1. `scratchpad_write()` in operations.py writes per-agent notes
2. CaseHistory serializes full TicketState including scratchpad at each step
3. Per SP5, personal data masked when serializing
4. Scratchpad cleared on case closure

## Chatbot Intent Classification (NEW)

### Decision
All user intent classification is done by Gemini LLM (gemini-3.5-flash-lite). No rule-based keyword matching. If Gemini is unavailable (API down), the fallback routes to `general_question` intent which itself uses Gemini for a natural response.

### Justification
- **Flexibility**: Handles any phrasing — formal, casual, misspelled, indirect
- **18 intents**: greeting, create_ticket, check_status, list_tickets, approve_ticket, reject_ticket, send_back_ticket, challenge_ticket, close_ticket, reopen_ticket, escalate_ticket, reassign_ticket, agent_activity, policy_question, leave_balance, payroll_info, escalate_human, general_question
- **Role-aware**: The classifier receives the user's role and adjusts intent possibilities accordingly (e.g., employees can't approve)
- **Confidence scoring**: Each classification includes a 0.0-1.0 confidence score

### Alternative Considered & Rejected
- **Rule-based keyword matching**: Brittle — "yo check my holidays" wouldn't match leave_balance with keyword rules
- **Hybrid (LLM + rules)**: Added complexity without benefit; Gemini handles all cases well
- **Multiple classifier models**: Overkill for 18 intents; single flash-lite call is fast and cheap
