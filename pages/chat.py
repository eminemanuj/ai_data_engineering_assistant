# ============================================================
# pages/chat.py
# ============================================================
# Renders the main chat area.
# Updated to support:
#   - "🔍 Explain in SQL Explainer" button on assistant messages
#     that contain SQL code blocks
#   - Receiving prefilled messages from the SQL Explainer page
# ============================================================

import re
import streamlit as st
from database.models import SessionLocal
from database import crud
from utils.groq_client import stream_response
from utils.session import (
    get_current_conversation_id, set_current_conversation_id,
    get_messages, add_message_to_session,
    send_sql_to_explainer, get_chat_prefill, clear_chat_prefill,
)
from tools.registry import detect_tool, get_tool
from config import APP_TITLE


# ============================================================
# SQL extraction helper
# ============================================================

def _extract_sql(content: str) -> str | None:
    """
    Extracts the first SQL code block from a markdown message.
    Returns the SQL string, or None if no SQL block found.
    """
    # Match ```sql ... ``` or ``` ... ``` blocks
    pattern = r"```(?:sql)?\s*([\s\S]*?)```"
    matches = re.findall(pattern, content, re.IGNORECASE)
    if matches:
        return matches[0].strip()

    # Fallback: look for SELECT / WITH / INSERT / UPDATE / DELETE
    sql_keywords = r"\b(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER)\b"
    if re.search(sql_keywords, content, re.IGNORECASE):
        return content.strip()

    return None


# ============================================================
# Welcome Screen
# ============================================================

def render_welcome():
    st.markdown(f"## 👋 Welcome to the {APP_TITLE}")
    st.markdown(
        "Ask me anything about **SQL, Python, PySpark, Airflow, "
        "ETL pipelines, data modeling**, or any data engineering topic."
    )
    st.divider()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("**🗄️ SQL**")
        st.caption("Write, optimize, and debug SQL for any database")
        st.code("Write a SQL query to find top 10 customers by revenue last month", language=None)

    with col2:
        st.markdown("**🔥 PySpark**")
        st.caption("Generate PySpark jobs and Spark SQL code")
        st.code("Write a PySpark job to read Parquet files and aggregate by date", language=None)

    with col3:
        st.markdown("**🌬️ Airflow**")
        st.caption("Build production-ready Airflow DAGs")
        st.code("Generate an Airflow DAG that runs an ETL job every day at 6am", language=None)

    st.divider()

    col4, col5, col6 = st.columns(3)

    with col4:
        st.markdown("**🐍 Python**")
        st.caption("Generate Python scripts and data pipelines")
        st.code("Write a Python script to connect to PostgreSQL and export to CSV", language=None)

    with col5:
        st.markdown("**🔄 ETL Design**")
        st.caption("Architect production-grade data pipelines")
        st.code("Design an ETL pipeline from Salesforce to Snowflake", language=None)

    with col6:
        st.markdown("**🎯 Interview Prep**")
        st.caption("Practice data engineering interviews")
        st.code("Give me 5 data engineering interview questions on window functions", language=None)

    st.divider()
    st.info("💡 **Tip:** After the AI generates a SQL query, click **🔍 Explain in SQL Explainer** to visualize its execution plan!")


# ============================================================
# Message History Display
# ============================================================

def render_messages(messages: list[dict]):
    """
    Renders chat messages. For assistant messages containing SQL,
    shows a '🔍 Explain in SQL Explainer' button below.
    """
    for i, msg in enumerate(messages):
        role = msg.get("role", "user")
        content = msg.get("content", "")
        tool = msg.get("tool_used")

        with st.chat_message(role):
            if role == "assistant" and tool:
                tool_obj = get_tool(tool)
                if tool_obj:
                    st.caption(f"{tool_obj.icon} {tool_obj.name}")

            st.markdown(content)

            # Show "Explain in SQL Explainer" button for assistant SQL messages
            if role == "assistant":
                sql = _extract_sql(content)
                if sql:
                    if st.button(
                        "🔍 Explain in SQL Explainer",
                        key=f"explain_{i}",
                        help="Send this SQL to the Visual Explainer for execution plan analysis",
                    ):
                        send_sql_to_explainer(sql)
                        st.rerun()


# ============================================================
# Main Chat Renderer
# ============================================================

def render_chat():
    messages = get_messages()
    conversation_id = get_current_conversation_id()

    # Check if SQL Explainer sent us a prefilled message
    prefill = get_chat_prefill()
    if prefill:
        clear_chat_prefill()
        _handle_user_input(prefill, conversation_id)
        return

    if not messages:
        render_welcome()
    else:
        render_messages(messages)

    if user_input := st.chat_input("Ask anything about data engineering..."):
        _handle_user_input(user_input, conversation_id)


def _handle_user_input(user_input: str, conversation_id: str | None):
    """Full flow: detect tool → show message → DB → stream AI → save."""

    tool_key = detect_tool(user_input)
    tool_obj = get_tool(tool_key)

    with st.chat_message("user"):
        st.markdown(user_input)
    add_message_to_session("user", user_input)

    if conversation_id is None:
        with SessionLocal() as db:
            conversation = crud.create_conversation(db, user_input)
            conversation_id = conversation.id
        set_current_conversation_id(conversation_id)

    with SessionLocal() as db:
        crud.add_message(
            db,
            conversation_id=conversation_id,
            role="user",
            content=user_input,
            tool_used=tool_key,
        )

    all_messages = get_messages()

    with st.chat_message("assistant"):
        if tool_obj:
            st.caption(f"{tool_obj.icon} Using: {tool_obj.name}")

        ai_response = st.write_stream(
            stream_response(
                conversation_history=all_messages,
                tool_key=tool_key,
            )
        )

    add_message_to_session("assistant", ai_response)

    with SessionLocal() as db:
        crud.add_message(
            db,
            conversation_id=conversation_id,
            role="assistant",
            content=ai_response,
            tool_used=tool_key,
        )

    # If AI generated SQL, show explainer button hint
    if _extract_sql(ai_response):
        st.rerun()
