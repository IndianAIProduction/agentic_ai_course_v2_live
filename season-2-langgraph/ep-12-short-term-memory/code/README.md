# Ep 12 — Memory & Checkpointing Part 1 (Student Notes)

**Level:** Core (production requirement) · **Study time:** 75 min
**Goal:** Give your agent **short-term memory** that **survives restarts** using checkpointers and threads — so it resumes exactly where it left off.

---

## 1. Two kinds of memory (don't confuse them)
- **Short-term (this conversation/thread):** the running message history + state. Handled by **checkpointers** — this episode.
- **Long-term (across sessions, "remembers me for weeks"):** a separate store — Ep 13.

---

## 2. Checkpointers + threads (the core mechanism)
A **checkpointer** saves the graph's state after each step. A **thread** (via `thread_id`) is one conversation's timeline.

```python
config = {"configurable": {"thread_id": "user-123"}}
app.invoke({"messages": [user_msg]}, config)   # state saved under this thread
app.invoke({"messages": [next_msg]}, config)   # continues the SAME conversation
```
Same `thread_id` → the agent remembers earlier turns. Different `thread_id` → a fresh conversation. This is how you support **many users** with isolated histories.

### Checkpointer options (dev → prod)
| Checkpointer | Use |
|---|---|
| `InMemorySaver` | dev/tests only — **lost on restart** |
| `SqliteSaver` | local persistence — **survives restart** |
| `PostgresSaver` | production (Ep 13) |

> **Job rule:** "Never use in-memory checkpointing in production." Interviewers check for this.

---

## 3. Durable execution = resume after crash
Because state is saved after each step, if the process crashes mid-run, you can **resume the same thread** and continue — no lost work. This "durable execution" is a stated production requirement for agents.

---

## 4. Build: a conversational agent that survives restarts
`code/final/memory_agent.py`:
- a chat agent compiled with `SqliteSaver`,
- a `thread_id` so turns accumulate,
- run it, stop it, run again → it **remembers** the earlier turns.

Run:
```bash
cd code/final
pip install langgraph-checkpoint-sqlite
python memory_agent.py        # say your name
python memory_agent.py        # ask "what's my name?" -> it remembers
```

**Expected output** (verified 30 Aug 2026 on `gpt-6-luna` · langgraph 1.2.11):
```text
# Run 1 (fresh DB):
YOU: Hi! My name is Aarav. Remember it.
AI: Hi Aarav! Nice to meet you. I'll remember your name for this chat and call you Aarav. ...

Conversation has 2 messages (persisted under thread 'demo-user').

# Run 2 (new process, same thread_id):
python memory_agent.py "What's my name?"
YOU: What's my name?
AI: Your name is Aarav. I'm remembering it for this chat. ...

Conversation has 4 messages (persisted under thread 'demo-user').
```
The message count grows (2 → 4) **across separate process runs** because state is saved to `chat_memory.sqlite` — the agent still knows your name after a restart. (Delete that file to start a fresh conversation.)

### Code walkthrough (step by step)
| Step | What it does | Why it matters |
|---|---|---|
| **STEP 1** | model + `DB_PATH` + `THREAD_ID` | thread_id = which conversation timeline |
| **STEP 2** | `chat_node` | answers using the full history in state |
| **STEP 3** | `SqliteSaver.from_conn_string` | writes state to a file → survives restart |
| **STEP 4** | `compile(checkpointer=...)` | attach persistence to the graph |
| **STEP 5** | pass `thread_id` in config | load/continue THIS timeline |
| **STEP 6** | `.invoke(...)` | prior messages auto-loaded + new ones saved |

---

## 5. What you learned
- Short-term vs long-term memory.
- Checkpointers + `thread_id` = per-conversation memory.
- `InMemorySaver` (dev) vs `SqliteSaver`/`PostgresSaver` (persistent).
- Durable execution / resume-after-crash.

## 6. Self-check
1. What does `thread_id` control?
2. Why never use `InMemorySaver` in production?
3. How does checkpointing enable resume-after-crash?

## 7. Homework
`exercises.md` — multi-user threads + prove restart persistence.

---

**Next (Ep 13):** Short-term memory is nice — next, memory that lasts **forever** (Postgres) plus **context engineering** (what to keep vs trim). A premium, in-demand skill.

---

## References & Verify (official docs · verified June 2026)
Master list: [`../../REFERENCES.md`](../../REFERENCES.md). Open them and verify it yourself.
- **Persistence / checkpointers (`InMemorySaver`, `SqliteSaver`, `PostgresSaver`):** https://docs.langchain.com/oss/python/langgraph/persistence
- **Add memory (short-term, `thread_id`):** https://docs.langchain.com/oss/python/langgraph/add-memory

> Tested with: `langgraph` 1.2.11 + `langgraph-checkpoint-sqlite` 3.1. Note: v1 uses `InMemorySaver` (was `MemorySaver`).
