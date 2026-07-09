# ============================================================
# database/crud.py
# ============================================================
# CRUD = Create, Read, Update, Delete
# All database operations live here — the UI and AI modules
# never touch SQLAlchemy directly. This separation means:
#   - Easy to swap SQLite for PostgreSQL later
#   - Clean, testable business logic
#   - One place to look when debugging DB issues
# ============================================================

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from database.models import Conversation, Message


# ============================================================
# Conversation Operations
# ============================================================

def create_conversation(db: Session, first_message: str) -> Conversation:
    """
    Creates a new conversation with a title derived from
    the first user message (truncated to 60 chars).
    """
    title = first_message[:60] + ("..." if len(first_message) > 60 else "")
    conversation = Conversation(
        id=str(uuid.uuid4()),
        title=title,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(conversation)
    db.flush()  # Flush to get the ID without committing
    return conversation


def get_all_conversations(db: Session) -> list[Conversation]:
    """
    Returns all conversations sorted by most recently updated.
    Used to populate the sidebar history list.
    """
    return (
        db.query(Conversation)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


def get_conversation(db: Session, conversation_id: str) -> Optional[Conversation]:
    """
    Fetches a single conversation with all its messages.
    Returns None if not found.
    """
    return db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()


def update_conversation_timestamp(db: Session, conversation_id: str):
    """
    Updates the 'updated_at' field so the conversation floats
    to the top of the history list when a new message is added.
    """
    db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).update({"updated_at": datetime.utcnow()})


def delete_conversation(db: Session, conversation_id: str):
    """
    Deletes a conversation and all its messages (cascade delete).
    """
    conversation = get_conversation(db, conversation_id)
    if conversation:
        db.delete(conversation)


# ============================================================
# Message Operations
# ============================================================

def add_message(
    db: Session,
    conversation_id: str,
    role: str,
    content: str,
    tool_used: Optional[str] = None
) -> Message:
    """
    Adds a new message to a conversation.
    Also updates the conversation's updated_at timestamp.

    Args:
        db: Database session
        conversation_id: UUID of the parent conversation
        role: 'user' or 'assistant'
        content: The message text
        tool_used: Which specialized tool was used (optional)
    """
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        tool_used=tool_used,
        created_at=datetime.utcnow(),
    )
    db.add(message)
    update_conversation_timestamp(db, conversation_id)
    db.flush()
    return message


def get_messages(db: Session, conversation_id: str) -> list[Message]:
    """
    Returns all messages for a conversation in chronological order.
    Used to reconstruct the chat history for the AI and the UI.
    """
    return (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )


def messages_to_groq_format(messages: list[Message]) -> list[dict]:
    """
    Converts ORM Message objects to the format Groq API expects:
    [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]

    This is used to send full conversation history to the AI,
    so it understands the context of the current message.
    """
    return [
        {"role": msg.role, "content": msg.content}
        for msg in messages
    ]
