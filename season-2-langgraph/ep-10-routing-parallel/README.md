# Ep 10 — Conditional Routing & Parallel Nodes (Student Notes)

**Level:** Core · **Study time:** 75 min
**Goal:** Make the agent **choose its own path** (conditional edges) and **do things at once** (parallel nodes), using **independent, task-matched LLMs per node** — the non-linear control flow that makes LangGraph beat plain chains.

---

## 1. Conditional routing (the agent decides)
A **conditional edge** picks the next node based on state.

```python
class RouteDecision(BaseModel):
    intent: Literal["math", "coding", "general"] = Field(
        description="Pick 'math' for calculations/equations, 'coding' for programming, else 'general'."
    )

classifier_llm = init_chat_model(CLASSIFIER_MODEL).with_structured_output(RouteDecision)

def route(state: RouteState) -> str:
    return {
        "math": "math_node",
        "coding": "coding_node",
    }.get(state["intent"], "general_node")

g.add_conditional_edges("classify", route, ["math_node", "coding_node", "general_node"])
```
- The router function returns the **name of the next node**. This is how agents branch on intent, retry on failure, or stop early.
- **Why structured output on `classifier_llm` only?** `classify` feeds Python routing logic (`route`), so `.with_structured_output(RouteDecision)` guarantees `decision.intent` is strictly `"math"`, `"coding"`, or `"general"` instead of a chatty sentence. Specialist nodes (`math_node`, `coding_node`, `general_node`) only return human-readable text (`answer: str`), so plain `init_chat_model(...)` is simpler and avoids extra JSON overhead.
- **Right-sized LLM per node:** Instead of one expensive model for everything, each role has its own `init_chat_model(...)` instance created once at module level and reused across calls — e.g., a small low-cost model for `classify` & `general_node`, a reasoning model for `math_node`, and a strong coding model for `coding_node`.

### `Command` — route + update in one step
A node can return a `Command(goto="node_x", update={...})` to both update state **and** decide where to go. Cleaner for complex flows (used in multi-agent handoffs, Ep 28).

### Loops
A conditional edge can point **back** to an earlier node — that's how the agent/tools loop (Ep 07) and self-correction (Ep 23) work. Always have a termination path (bounded autonomy).

---

## 2. Parallel nodes (fan-out / fan-in)
If two LLM calls don't depend on each other, run them **in parallel** to save real wall-clock time:

```
        ┌→ [pros_analyst]  ─┐
[START]─┤                   ├→ [combine] → END
        └→ [risks_analyst] ─┘
```
- **Fan-out:** add edges from `START` to both `pros_analyst` and `risks_analyst` → both independent LLMs run concurrently.
- **Fan-in:** both write into `analyses: Annotated[list[str], add]` (Ep 09 reducer!) so concurrent outputs **merge** instead of overwriting, then `combine` synthesizes them with a stronger model (`SYNTH_MODEL`).

> Parallel + reducers go together: without `Annotated[list[str], add]`, parallel writes clobber each other (a classic bug).

---

## 3. Build
`code/final/routing_parallel_llm.py` (follow along in `code/start/routing_parallel_llm.py`):
- **Part 1 — LLM Conditional Routing:** a small classifier LLM routes queries to independent `math_node`, `coding_node`, or `general_node` LLMs.
- **Part 2 — LLM Parallel Fan-out / Fan-in:** `pros_analyst` and `risks_analyst` run concurrently using fast low-cost LLMs, then `combine` synthesizes both via `SYNTH_MODEL`.

### Setup & Run
1. Configure your API key in `.env` (or override any per-node model env var such as `CLASSIFIER_MODEL`, `MATH_MODEL`, `CODING_MODEL`, `GENERAL_MODEL`, `PROS_MODEL`, `RISKS_MODEL`, `SYNTH_MODEL` — e.g. `CLASSIFIER_MODEL=ollama:llama3.2`).
2. Run:
```bash
cd code/final
python routing_parallel_llm.py
```

**Sample output structure** *(exact LLM wording varies per run)*:
```text
Task LLMs -> classifier=openai:gpt-6-luna, math=openai:gpt-6-astra, coding=openai:gpt-6.1-sol, general=openai:gpt-6-luna, pros=openai:gpt-6-luna, risks=openai:gpt-6-luna, synth=openai:gpt-6.1-sol

1. LLM Conditional Routing Demo (independent LLM per task):
  Query: What is 15% of 240 plus 18?
  Classifier (openai:gpt-6-luna) -> math | Handler LLM: openai:gpt-6-astra
  Answer: ...

  Query: Write a 2-line Python function to check if a string is a palindrome.
  Classifier (openai:gpt-6-luna) -> coding | Handler LLM: openai:gpt-6.1-sol
  Answer: ...

  Query: Why do seasons change on Earth?
  Classifier (openai:gpt-6-luna) -> general | Handler LLM: openai:gpt-6-luna
  Answer: ...

2. LLM Parallel Fan-out / Fan-in Demo:
  Topic: Using autonomous AI agents in customer support

[Pros · openai:gpt-6-luna]
...

[Risks · openai:gpt-6-luna]
...

Final Summary (openai:gpt-6.1-sol): ...
```
> Parallel order isn't guaranteed — `[Pros]` or `[Risks]` may finish first; the `add` reducer preserves both before `combine` runs.

### Code walkthrough (step by step)
| Step | What it does | Why it matters |
|---|---|---|
| **STEP 1** | `load_dotenv()` + 7 model env vars | Each node can use its own provider & cost tier |
| **STEP 2** | `RouteState`, `RouteDecision`, & pre-created LLMs | Creates `classifier_llm` (structured), `math_llm`, `coding_llm`, `general_llm` once |
| **STEP 3** | `classify` node | Small, low-cost LLM picks `"math"`, `"coding"`, or `"general"` |
| **STEP 4** | `route` function | Maps `state["intent"]` to the exact next node name |
| **STEP 5** | `math_node`, `coding_node`, `general_node` | Each node invokes its own task-matched LLM directly |
| **STEP 6** | `build_router()` | Wires `START → classify → conditional edges → specialists → END` |
| **STEP 7** | `ParState` + `pros_llm` / `risks_llm` / `synth_llm` | `analyses: Annotated[list[str], add]` merges parallel writes |
| **STEP 8** | `pros_analyst`, `risks_analyst`, `combine` | Two independent analysts + one stronger fan-in synthesizer |
| **STEP 9** | `build_parallel()` + `main()` | Wires fan-out/fan-in diamond and runs both LLM demos |

---

## 4. What you learned
- Conditional edges = dynamic branching; the router returns the next node name.
- `.with_structured_output(...)` keeps LLM classification reliable for routing decisions.
- Independent `init_chat_model(...)` instances created once per role let you optimize cost, speed, and quality per node.
- `Command` = update + route together; loops need a clear termination path.
- Parallel fan-out/fan-in + `add` reducer = concurrent execution without overwriting state.

## 5. Self-check
1. What does a routing function return?
2. Why does `classifier_llm` use `.with_structured_output(RouteDecision)` while `math_llm` / `coding_llm` / `general_llm` do not?
3. Why must parallel nodes write to a reduced field (`Annotated[list[str], add]`)?
4. How do you prevent an infinite loop in a cyclic graph?

## 6. Homework
`exercises.md` — add a `"translate"` route, mix model providers via `.env`, add a 3rd parallel analyst, break/fix the `add` reducer, add structured output to a specialist, and build a bounded cyclic loop.

---

**Next (Ep 11):** A real toolbox — many tools, at scale, that **fail gracefully** with `ToolNode`, retries, and errors-as-state.

---

## References & Verify (official docs)
Master list: [`../../REFERENCES.md`](../../REFERENCES.md). Open them and verify it yourself.
- **Graph API (conditional edges, `Command`, parallel branches):** https://docs.langchain.com/oss/python/langgraph/graph-api
- **Workflows & agents (parallel / `Send` API):** https://docs.langchain.com/oss/python/langgraph/workflows-agents
- **Models / `init_chat_model`:** https://docs.langchain.com/oss/python/langchain/models
- **Structured output:** https://docs.langchain.com/oss/python/langchain/structured-output

> Tested with: `langgraph` 1.2.11.
