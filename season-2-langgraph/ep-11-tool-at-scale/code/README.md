# Ep 11 — Tools at Scale: ToolNode, Retries & Errors (Student Notes)

**Level:** Core · **Study time:** 70 min
**Goal:** Run many tools reliably — graceful failures, retries, and treating tool errors as **state the agent can react to**.

---

## 1. The problem
A real agent has 5–15 tools. Tools fail: bad args, timeouts, rate limits, API down. **One crashing tool shouldn't kill the whole agent.** Production tool orchestration is exactly what this episode hardens.

---

## 2. Concepts

### 2.1 `ToolNode` (prebuilt, scales cleanly)
You already met it in Ep 07. It:
- runs **all** tool calls the model requested (even in parallel),
- returns each result as a `ToolMessage`,
- can **catch tool errors** and feed them back to the model instead of crashing (`handle_tool_errors=True`).

### 2.2 Errors as state (let the agent recover)
When a tool fails, the error becomes a `ToolMessage` the model reads. A good agent then **retries differently** or **picks another tool**. This is far more robust than crashing.

### 2.3 Retries with `RetryPolicy` (transient failures)
> **Two words:** a **transient** error is a *temporary* glitch that often fixes itself if you just try again (a network blip, a "server busy" 429/503). **Backoff** means waiting a little longer between each retry (e.g. 1s, then 2s, then 4s) so you don't hammer a struggling service.

Network blips and rate limits are transient. Attach a **retry policy** to a node so LangGraph retries automatically with backoff:
```python
from langgraph.types import RetryPolicy
graph.add_node("tools", ToolNode(tools), retry_policy=RetryPolicy(max_attempts=3))
```
> Retry **transient** errors (timeouts, 429/503). Do **not** blindly retry validation errors — fix the input.

### 2.4 Validation first
Validate tool args (Pydantic schemas — Ep 03/04) so bad inputs are rejected *before* an external call, saving cost and avoiding errors.

---

## 3. Build: an agent with 5+ tools and graceful failure
`code/final/tools_at_scale.py`:
- 5 tools (one deliberately flaky),
- `ToolNode(handle_tool_errors=True)` so failures become messages,
- a `RetryPolicy` on the tools node,
- the agent recovering from a failed tool.

Run:
```bash
cd code/final
python tools_at_scale.py
```

**Expected output** (verified 30 Aug 2026 on `gpt-6-luna` · langgraph 1.2.11):
```text
USER: Get the stock price of TCS. If it fails, just tell me it's temporarily unavailable.

AI: Current TCS stock price: ₹1,234.50.
```
> The flaky tool fails ~60% of the time. Thanks to `RetryPolicy` + `handle_tool_errors`, the agent retries/recovers and still answers — the exact wording varies per run.

### Code walkthrough (step by step)
| Step | What it does | Why it matters |
|---|---|---|
| **STEP 1** | load `.env` + model | one place to swap the model |
| **STEP 2** | 4 normal tools | "tools at scale" = a real toolbox |
| **STEP 3** | `flaky_stock_price` | fails ~60% to demo retries/recovery |
| **STEP 4** | `bind_tools(...)` | model can pick any tool |
| **STEP 5** | `agent_node` | calls the model with the toolbox |
| **STEP 6** | `ToolNode(handle_tool_errors=True)` + `retry_policy=RetryPolicy(...)` | crash → message; transient → auto-retry |
| **STEP 7** | invoke on the flaky tool | SEE it survive and answer |

---

## 4. What you learned
- `ToolNode` scales tool execution + can catch errors.
- **Errors-as-state** lets the agent recover instead of crash.
- `RetryPolicy` for transient failures (with judgment).
- Validate args before external calls.

## 5. Self-check
1. What does `handle_tool_errors=True` do?
2. Which errors should you retry — and which not?
3. Why is "errors as state" more robust than raising?

## 6. Homework
`exercises.md` — add a flaky tool, attach a retry policy, and show recovery.

---

**Next (Ep 12):** Your agent forgets everything between runs. Next: **memory + checkpointing** so it can resume exactly where it left off — even after a crash.

---

## References & Verify (official docs · verified June 2026)
Master list: [`../../REFERENCES.md`](../../REFERENCES.md). Open them and verify it yourself.
- **`ToolNode` (parallel exec + error handling):** https://docs.langchain.com/oss/python/langgraph/workflows-agents
- **Tool error handling via middleware (`create_agent`):** https://docs.langchain.com/oss/python/langchain/agents
- **Retry policies (`retry_policy=` on `add_node`):** https://docs.langchain.com/oss/python/langgraph/fault-tolerance

> Tested with: `langgraph` 1.2.11. `RetryPolicy` lives in `langgraph.types`; the `add_node` parameter is `retry_policy=` (the old `retry=` kwarg is deprecated).
