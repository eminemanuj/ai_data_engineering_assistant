# ============================================================
# pages/sidebar.py
# ============================================================
# Renders the sidebar UI:
#   - App branding and version
#   - Page navigation: Chat | SQL Explainer
#   - "New Chat" button
#   - Conversation history list
#   - Tools reference panel
#   - Model info footer
# ============================================================

import streamlit as st
from database.models import SessionLocal
from database import crud
from utils.session import (
    start_new_conversation, load_conversation,
    get_current_conversation_id, get_active_page, set_active_page
)
from tools.registry import get_all_tools
from config import APP_TITLE, APP_VERSION, GROQ_MODEL


def render_sidebar():
    with st.sidebar:
        # ── Branding ─────────────────────────────────────────
        st.markdown(f"## ⚙️ {APP_TITLE}")
        st.markdown(f"`v{APP_VERSION}` · `{GROQ_MODEL}`")
        st.divider()

        # ── Page Navigation ───────────────────────────────────
        st.markdown("#### 🧭 Navigation")

        active_page = get_active_page()

        col_chat, col_explainer = st.columns(2)

        with col_chat:
            if st.button(
                "💬 Chat",
                use_container_width=True,
                type="primary" if active_page == "chat" else "secondary",
            ):
                set_active_page("chat")
                st.rerun()

        with col_explainer:
            if st.button(
                "🔍 SQL Explainer",
                use_container_width=True,
                type="primary" if active_page == "sql_explainer" else "secondary",
            ):
                set_active_page("sql_explainer")
                st.rerun()

        st.divider()

        # ── New Chat Button ───────────────────────────────────
        if st.button("➕ New Chat", use_container_width=True):
            start_new_conversation()
            set_active_page("chat")
            st.rerun()

        st.divider()

        # ── Conversation History ──────────────────────────────
        st.markdown("#### 💬 Chat History")

        with SessionLocal() as db:
            conversations = crud.get_all_conversations(db)

        if not conversations:
            st.caption("No chats yet. Ask something to get started!")
        else:
            current_id = get_current_conversation_id()

            for conv in conversations:
                is_active = conv.id == current_id
                label = f"{'▶ ' if is_active else ''}{conv.title}"

                col1, col2 = st.columns([5, 1])

                with col1:
                    if st.button(
                        label,
                        key=f"conv_{conv.id}",
                        use_container_width=True,
                        help=conv.created_at.strftime("%b %d, %Y %H:%M"),
                    ):
                        with SessionLocal() as db:
                            messages = crud.get_messages(db, conv.id)
                            msg_dicts = crud.messages_to_groq_format(messages)
                        load_conversation(conv.id, msg_dicts)
                        set_active_page("chat")
                        st.rerun()

                with col2:
                    if st.button("🗑", key=f"del_{conv.id}", help="Delete"):
                        with SessionLocal() as db:
                            crud.delete_conversation(db, conv.id)
                        if is_active:
                            start_new_conversation()
                        st.rerun()

        st.divider()

        # ── Tools Reference ───────────────────────────────────
        with st.expander("🛠️ Available Tools", expanded=False):
            st.caption(
                "The assistant auto-detects what you need. "
                "You can also mention a tool by name."
            )
            for tool in get_all_tools():
                st.markdown(f"{tool.icon} **{tool.name}**")
                st.caption(tool.description)

        st.divider()

        # ── Footer ────────────────────────────────────────────
        st.caption("Powered by Groq + Llama 3")
        st.caption("Built for Data Engineers 🚀")
