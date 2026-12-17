# Ep 12 — Exercises

1. Run the agent with two different `thread_id`s and confirm the conversations are isolated.
2. Tell it 3 facts across separate runs; confirm it recalls all of them in a 4th run.
3. Switch from `SqliteSaver` to `InMemorySaver`; restart; show memory is lost. Explain why that's unfit for prod.
4. Add a tiny CLI loop so you can chat continuously within one run (still persisted).
5. Inspect the sqlite file exists after running; delete it to "reset" memory.
6. **Interview:** "How does a LangGraph agent remember a conversation and survive a crash?" — mention checkpointer, thread_id, persisted state per step.

## Solution hints
- thread_id namespaces each conversation's saved state.
- Durable execution: state saved after each node → resume the thread to continue.
