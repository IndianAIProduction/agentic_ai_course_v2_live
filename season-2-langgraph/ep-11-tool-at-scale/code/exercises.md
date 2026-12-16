# Ep 11 — Exercises

1. Add 2 more tools (e.g. `send_email` mock, `db_query` mock) for 7 total.
2. Make `flaky_stock_price` fail 100% of the time; confirm the agent degrades gracefully (no crash).
3. Tune `RetryPolicy(max_attempts=...)` and add a custom `retry_on` for only `ConnectionError`/timeouts.
4. Add Pydantic-validated args to one tool; feed bad args and confirm rejection before any external call.
5. Distinguish in writing: which of your tools' errors are transient (retry) vs permanent (don't retry)?
6. **Interview:** "How do you make an agent's tool use reliable?" — mention validation, handle_tool_errors, retries for transient failures, fallbacks.

## Solution hints
- `RetryPolicy(retry_on=(ConnectionError, TimeoutError))`.
- Permanent: validation errors, 4xx (except 429); Transient: timeouts, 429, 503.
