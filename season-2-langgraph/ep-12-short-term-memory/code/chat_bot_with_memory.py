from __future__ import annotations

import os
import sqlite3
import gradio as gr
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.sqlite import SqliteSaver


load_dotenv()
MODEL = os.getenv("OPENAI_MODEL", "openai:gpt-6-luna")
DB_PATH = os.path.join(os.path.dirname(__file__), "chat_memory.sqlite")
THREAD_ID = "indian_ai_user_1"


llm = init_chat_model(MODEL)
SYSTEM = SystemMessage(
    content="You are a friendly assistant. Use what you remember about the user."
)


def chat_node(state: MessagesState) -> dict:
    return {"messages": [llm.invoke([SYSTEM, *state["messages"]])]}

def build_graph(checkpointer: SqliteSaver):
    graph = StateGraph(MessagesState)
    graph.add_node("chat", chat_node)
    graph.add_edge(START, "chat")
    # graph.add_edge("chat", END)
    return graph.compile(checkpointer=checkpointer)

class MemoryChatbot:
    def __init__(self, app, thread_id: str = THREAD_ID) -> None:
        self.app = app
        self.thread_id = thread_id

    def chat_bot(self, message: str, history) -> str:
        config = {"configurable": {"thread_id": self.thread_id}}
        result = self.app.invoke(
            {"messages": [{"role": "user", "content": message}]},
            config,
        )

        return result["messages"][-1].content


def main() -> None:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    try:
        checkpointer = SqliteSaver(conn)
        app = build_graph(checkpointer)

        chatbot = MemoryChatbot(app, thread_id=THREAD_ID)
        gr.ChatInterface(
            chatbot.chat_bot,
            title="LangGraph Memory Agent",
            description=f"Persistent SQLite memory (thread_id: {THREAD_ID})",
        ).launch(share=True)
    finally:
        conn.close()

if __name__=="__main__":
    main()


