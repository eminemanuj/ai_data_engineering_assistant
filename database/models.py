# ============================================================
# database/models.py
# ============================================================
# Defines the SQLite database schema using SQLAlchemy ORM.
# Two tables:
#   - Conversation: stores each chat session (with a title)
#   - Message: stores individual messages within conversations
#
# SQLAlchemy ORM maps Python classes → database tables,
# so we never write raw SQL for database operations.
# ============================================================

from datetime import datetime
from sqlalchemy import (
    Column, String, Text, DateTime, Integer, ForeignKey, create_engine
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from config import DB_URL

# Base class that all ORM models inherit from
Base = declarative_base()


class Conversation(Base):
    """
    Represents a single chat session.
    Each conversation has a unique ID (UUID string), a title
    (auto-generated from the first user message), and timestamps.
    """
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True)           # UUID as string
    title = Column(String(200), nullable=False)          # First ~50 chars of first message
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # One conversation → many messages (cascade delete)
    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at"
    )

    def __repr__(self):
        return f"<Conversation id={self.id[:8]}... title='{self.title[:30]}'>"


class Message(Base):
    """
    Represents a single message within a conversation.
    Role is either 'user' or 'assistant'.
    Tool is which specialized tool was used (e.g. 'SQL Generator').
    """
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id"),
        nullable=False
    )
    role = Column(String(20), nullable=False)    # 'user' or 'assistant'
    content = Column(Text, nullable=False)       # The actual message text
    tool_used = Column(String(100), nullable=True)  # e.g. 'SQL Generator'
    created_at = Column(DateTime, default=datetime.utcnow)

    # Link back to parent conversation
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self):
        return f"<Message role={self.role} tool={self.tool_used}>"


# ------------------------------------------------------------
# Database Engine & Session Factory
# ------------------------------------------------------------

# create_engine creates the connection to SQLite
engine = create_engine(
    DB_URL,
    connect_args={"check_same_thread": False}  # Required for SQLite + Streamlit
)

# SessionLocal is a factory that creates database sessions
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db():
    """
    Creates all tables in the database if they don't exist.
    Safe to call on every app startup — won't overwrite existing data.
    """
    Base.metadata.create_all(bind=engine)


def get_db():
    """
    Context manager for database sessions.
    Usage:
        with get_db() as db:
            db.query(Conversation).all()
    Automatically commits on success, rolls back on error.
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
