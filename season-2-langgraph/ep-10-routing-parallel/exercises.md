# Ep 10 — Exercises

Build on `code/final/routing_parallel_llm.py`:

1. **Add a 4th route (`"translate"`):** Update `RouteDecision` (`Literal["math", "coding", "general", "translate"]`), add `TRANSLATE_MODEL`, `translate_llm`, and `translate_node`, then wire it in `route()` and `build_router()`.
2. **Mix providers via `.env`:** Override `CLASSIFIER_MODEL` and `GENERAL_MODEL` with a fast/local model (e.g., `ollama:llama3.2`) while keeping stronger cloud models for `MATH_MODEL` and `CODING_MODEL`, and verify the `Handler LLM` output.
3. **3-way parallel fan-out:** Add a third parallel worker (`examples_analyst` with `EXAMPLES_MODEL` and `examples_llm`) to `build_parallel()` and confirm all three analyses merge into `combine`.
4. **Break the reducer:** Change `analyses: Annotated[list[str], add]` in `ParState` to `analyses: list[str]`, run `routing_parallel_llm.py`, and explain what breaks and why.
5. **Structured specialist output:** Add `.with_structured_output(MathAnswer)` (`steps: list[str]`, `final_answer: str`) to `math_llm` and format both fields inside `math_node`.
6. **Bounded cyclic loop:** Build a separate small graph where a node routes back to itself via `add_conditional_edges` using a `count` field in state and exits to `END` after 3 loops.
7. **Interview:** "How does LangGraph do branching and parallelism, and why assign different LLMs per node?" — mention `add_conditional_edges` + structured output routing, fan-out/fan-in + reducers, and cost/latency/accuracy trade-offs.

## Solution hints
- Keep `RouteDecision` values aligned with the keys in `route()` (`"translate"` -> `"translate_node"`), and include `"translate_node"` in `add_conditional_edges("classify", route, [...])`.
- Add both `g.add_edge(START, "examples_analyst")` and `g.add_edge("examples_analyst", "combine")` for 3-way fan-out/fan-in.
- For Q5, define `class MathAnswer(BaseModel)` and attach `.with_structured_output(MathAnswer)` to `math_llm` once at module level.
- Termination: in the router function, return `END` when `state["count"] >= 3`, otherwise return the loop node name.
