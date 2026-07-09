# ============================================================
# app.py
# ============================================================
# Main entry point for the AI Data Engineering Assistant.
# Run with: streamlit run app.py
#
# Pages:
#   - Chat          → AI conversation for data engineering tasks
#   - SQL Explainer → Visual execution plan analyzer (merged feature)
#
# Navigation is handled via session_state["active_page"]
# set by sidebar buttons — no Streamlit multi-page routing needed.
# ============================================================

import streamlit as st
from config import APP_TITLE, APP_ICON
from database.models import init_db
from utils.session import init_session, get_active_page
from pages.sidebar import render_sidebar
from pages.chat import render_chat
from pages.sql_explainer import render_sql_explainer


# ============================================================
# Page Configuration (must be the very first Streamlit call)
# ============================================================
st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "https://github.com/yourusername/ai-data-engineering-assistant",
        "Report a bug": "https://github.com/yourusername/ai-data-engineering-assistant/issues",
        "About": f"# {APP_TITLE}\nYour AI-powered Senior Data Engineer.",
    }
)


# ============================================================
# Global CSS
# ============================================================
st.markdown("""
<style>
    /* Cleaner code blocks */
    .stMarkdown pre {
        border-radius: 8px;
    }

    /* Sidebar tool buttons */
    .stSidebar .stButton button {
        text-align: left;
        font-size: 0.85rem;
    }

    /* Tool badge on chat messages */
    .stChatMessage [data-testid="stCaptionContainer"] {
        opacity: 0.7;
        font-size: 0.75rem;
    }

    /* SQL Explainer tab active indicator */
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# One-Time Initialization
# ============================================================
init_db()       # Create SQLite tables if they don't exist
init_session()  # Set session state defaults


# ============================================================
# Render
# ============================================================
render_sidebar()

active_page = get_active_page()

if active_page == "sql_explainer":
    render_sql_explainer()
else:
    render_chat()
