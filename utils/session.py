# ============================================================
# utils/session.py
# ============================================================
# Manages Streamlit session state in one place.
# Streamlit reruns the entire script on every user interaction,
# so session_state is how we persist values between reruns.
#
# Updated to support:
#   - Active page navigation (chat / sql_explainer)
#   - Cross-page communication:
#       Chat → Explainer: send a SQL query to be analyzed
#       Explainer → Chat: send a prefilled message
# ============================================================

import streamlit as st
from typing import Optional


# ============================================================
# Session State Keys (constants avoid typos)
# ============================================================
KEY_CURRENT_CONVERSATION_ID = "current_conversation_id"
KEY_MESSAGES        = "messages"         # In-memory chat buffer
KEY_ACTIVE_TOOL     = "active_tool"      # Currently detected tool
KEY_ACTIVE_PAGE     = "active_page"      # "chat" | "sql_explainer"
KEY_EXPLAINER_SQL   = "explainer_sql"    # SQL sent from chat → explainer
KEY_CHAT_PREFILL    = "chat_prefill"     # Message prefilled from explainer → chat


# ============================================================
# Initialization
# ============================================================

def init_session():
    """
    Initializes all session state keys with default values.
    Safe to call multiple times — only sets keys that don't exist yet.
    """
    defaults = {
        KEY_CURRENT_CONVERSATION_ID: None,
        KEY_MESSAGES:     [],
        KEY_ACTIVE_TOOL:  None,
        KEY_ACTIVE_PAGE:  "chat",
        KEY_EXPLAINER_SQL: None,
        KEY_CHAT_PREFILL:  None,
    }
    for key, default_value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default_value


# ============================================================
# Page Navigation
# ============================================================

def get_active_page() -> str:
    return st.session_state.get(KEY_ACTIVE_PAGE, "chat")

def set_active_page(page: str):
    """page = 'chat' | 'sql_explainer'"""
    st.session_state[KEY_ACTIVE_PAGE] = page


# ============================================================
# Cross-page: Chat → SQL Explainer
# ============================================================

def send_sql_to_explainer(sql: str):
    """Called from chat.py when user clicks 'Explain in SQL Explainer'."""
    st.session_state[KEY_EXPLAINER_SQL] = sql
    st.session_state[KEY_ACTIVE_PAGE] = "sql_explainer"

def get_explainer_sql() -> Optional[str]:
    return st.session_state.get(KEY_EXPLAINER_SQL)

def clear_explainer_sql():
    st.session_state[KEY_EXPLAINER_SQL] = None


# ============================================================
# Cross-page: SQL Explainer → Chat
# ============================================================

def prefill_chat_message(message: str):
    """Called from sql_explainer.py when user clicks 'Take this to Chat'."""
    st.session_state[KEY_CHAT_PREFILL] = message
    st.session_state[KEY_ACTIVE_PAGE] = "chat"

def get_chat_prefill() -> Optional[str]:
    return st.session_state.get(KEY_CHAT_PREFILL)

def clear_chat_prefill():
    st.session_state[KEY_CHAT_PREFILL] = None


# ============================================================
# Conversation State
# ============================================================

def get_current_conversation_id() -> Optional[str]:
    return st.session_state.get(KEY_CURRENT_CONVERSATION_ID)

def set_current_conversation_id(conversation_id: Optional[str]):
    st.session_state[KEY_CURRENT_CONVERSATION_ID] = conversation_id

def start_new_conversation():
    st.session_state[KEY_CURRENT_CONVERSATION_ID] = None
    st.session_state[KEY_MESSAGES] = []
    st.session_state[KEY_ACTIVE_TOOL] = None

def load_conversation(conversation_id: str, messages: list[dict]):
    st.session_state[KEY_CURRENT_CONVERSATION_ID] = conversation_id
    st.session_state[KEY_MESSAGES] = messages
    st.session_state[KEY_ACTIVE_TOOL] = None


# ============================================================
# Message Buffer
# ============================================================

def get_messages() -> list[dict]:
    return st.session_state.get(KEY_MESSAGES, [])

def add_message_to_session(role: str, content: str):
    st.session_state[KEY_MESSAGES].append({"role": role, "content": content})


# ============================================================
# Active Tool
# ============================================================

def get_active_tool() -> Optional[str]:
    return st.session_state.get(KEY_ACTIVE_TOOL)

def set_active_tool(tool_key: Optional[str]):
    st.session_state[KEY_ACTIVE_TOOL] = tool_key
