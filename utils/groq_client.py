# ============================================================
# utils/groq_client.py
# ============================================================
# Single point of contact with the Groq API.
# All AI calls go through this module — nowhere else in the
# app calls Groq directly. This means:
#   - Easy to swap providers (OpenAI, Anthropic) in one place
#   - Centralized error handling and logging
#   - Consistent retry logic for production reliability
#
# Architecture fix #1 (from Prompt 6):
#   Problem: Groq client was being re-initialized on every
#   Streamlit rerun (every message = new connection overhead).
#   Solution: Use Streamlit's @st.cache_resource to create
#   the client once and reuse it across all reruns.
# ============================================================

import streamlit as st
from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, MAX_TOKENS, TEMPERATURE, SYSTEM_PROMPT
from tools.registry import get_tool_prompt


# ============================================================
# Cached Groq Client (Production Fix #1)
# ============================================================

@st.cache_resource
def get_groq_client() -> Groq:
    """
    Creates and caches a single Groq client for the entire app.
    @st.cache_resource ensures this runs only ONCE per server
    session — not once per user interaction.

    Without this, the client is re-initialized on every Streamlit
    rerun (every button click, every message), which wastes
    connection overhead and slows the app.
    """
    return Groq(api_key=GROQ_API_KEY)


# ============================================================
# AI Response Generation
# ============================================================

def generate_response(
    conversation_history: list[dict],
    tool_key: str | None = None,
) -> str:
    """
    Sends a conversation to Groq and returns the AI response.

    Args:
        conversation_history: List of {"role": ..., "content": ...} dicts
                              (full conversation for context)
        tool_key: Optional tool key to inject specialized instructions

    Returns:
        The AI's response as a string.

    Raises:
        Exception: Propagated to caller with user-friendly message.
    """
    client = get_groq_client()

    # Build the system message — combine base persona + tool instructions
    tool_prompt = get_tool_prompt(tool_key)
    system_content = SYSTEM_PROMPT
    if tool_prompt:
        system_content += f"\n\n### Current Task Instructions:\n{tool_prompt}"

    # Messages sent to Groq: system + full conversation history
    messages = [
        {"role": "system", "content": system_content},
        *conversation_history,  # Expands the full history list
    ]

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            max_tokens=MAX_TOKENS,
            temperature=TEMPERATURE,
        )
        return response.choices[0].message.content

    except Exception as e:
        # Re-raise with a user-friendly prefix so the UI can display it
        raise RuntimeError(f"Groq API error: {str(e)}") from e


def stream_response(
    conversation_history: list[dict],
    tool_key: str | None = None,
):
    """
    Streams the AI response token-by-token.
    Used with st.write_stream() for a real-time typing effect.

    Yields:
        str chunks as they arrive from the API.
    """
    client = get_groq_client()

    tool_prompt = get_tool_prompt(tool_key)
    system_content = SYSTEM_PROMPT
    if tool_prompt:
        system_content += f"\n\n### Current Task Instructions:\n{tool_prompt}"

    messages = [
        {"role": "system", "content": system_content},
        *conversation_history,
    ]

    try:
        with client.chat.completions.stream(
            model=GROQ_MODEL,
            messages=messages,
            max_tokens=MAX_TOKENS,
            temperature=TEMPERATURE,
        ) as stream:
            for text in stream.text_stream:
                yield text

    except Exception as e:
        yield f"\n\n❌ **Error:** {str(e)}"
