"""Streamlit demo for SmartDesk/R20 Agent."""

from __future__ import annotations

import sys
from pathlib import Path
from uuid import uuid4

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.agent.agent_core import agent
from app.ingestion.pipeline import process_and_ingest
from app.storage.vector_store import VectorStore
from app.utils import config


st.set_page_config(page_title="SmartDesk/R20 Agent", layout="wide")
st.title("SmartDesk/R20 Agent")

if "messages" not in st.session_state:
    st.session_state.messages = []


def ask_agent(command: str) -> None:
    st.session_state.messages.append({"role": "user", "content": command})
    plan = agent.explain_plan(command)
    reply = agent.run(command)
    st.session_state.messages.append({"role": "assistant", "content": reply, "plan": plan})


with st.sidebar:
    st.header("Knowledge Base")
    uploaded = st.file_uploader(
        "Upload document",
        type=["txt", "md", "pdf", "csv", "json"],
    )
    if uploaded is not None and st.button("Ingest document"):
        upload_dir = config.DATA_DIR / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        safe_name = Path(uploaded.name).name
        target = upload_dir / f"{uuid4().hex}_{safe_name}"
        target.write_bytes(uploaded.getvalue())
        count = process_and_ingest(str(target), VectorStore())
        st.success(f"Ingested {count} chunks")

    st.header("R20 Robot")
    st.caption("Try: 机器人前进1秒 / 左转0.5秒 / 停止机器人 / 读取机器人电量 / 导航到 1.0 0.5")
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Forward"):
            ask_agent("机器人前进1秒")
    with c2:
        if st.button("Stop"):
            ask_agent("停止机器人")
    with c3:
        if st.button("Status"):
            ask_agent("读取机器人状态和电量")

    st.header("STM32 Desk")
    st.caption("Try: 打开台灯 / 打开风扇 / 读取环境状态 / 自动调节环境 / 开启告警")


for item in st.session_state.messages:
    with st.chat_message(item["role"]):
        st.write(item["content"])
        if item["role"] == "assistant" and item.get("plan"):
            with st.expander("Agent plan"):
                st.json(item["plan"])

query = st.chat_input("Ask about your knowledge base, STM32 board, or R20 robot")
if query:
    with st.chat_message("user"):
        st.write(query)

    plan = agent.explain_plan(query)
    reply = agent.run(query)
    st.session_state.messages.append({"role": "user", "content": query})
    st.session_state.messages.append({"role": "assistant", "content": reply, "plan": plan})
    with st.chat_message("assistant"):
        st.write(reply)
        with st.expander("Agent plan"):
            st.json(plan)
