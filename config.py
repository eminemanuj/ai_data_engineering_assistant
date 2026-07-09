# ============================================================
# config.py
# ============================================================
# Central configuration file for the entire application.
# Loads settings from .env and provides them as constants.
# All other modules import from here — no scattered os.getenv()
# calls throughout the codebase.
# ============================================================

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from the project root
load_dotenv()

# ------------------------------------------------------------
# Project Paths
# ------------------------------------------------------------
BASE_DIR = Path(__file__).parent          # Project root directory
DATA_DIR = BASE_DIR / "data"              # SQLite and data files
DATA_DIR.mkdir(exist_ok=True)            # Create if it doesn't exist

# ------------------------------------------------------------
# Groq API Settings
# ------------------------------------------------------------
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama3-70b-8192")

# Validate that the API key is set
if not GROQ_API_KEY:
    raise EnvironmentError(
        "GROQ_API_KEY is not set. "
        "Please copy .env.example to .env and add your Groq API key. "
        "Get one free at: https://console.groq.com/keys"
    )

# ------------------------------------------------------------
# Model Parameters
# ------------------------------------------------------------
MAX_TOKENS: int = 4096          # Max tokens per AI response
TEMPERATURE: float = 0.3        # Lower = more precise/deterministic

# ------------------------------------------------------------
# Database Settings
# ------------------------------------------------------------
DB_PATH: str = str(DATA_DIR / os.getenv("DATABASE_PATH", "chat_history.db").split("/")[-1])
DB_URL: str = f"sqlite:///{DB_PATH}"

# ------------------------------------------------------------
# App Settings
# ------------------------------------------------------------
APP_TITLE: str = os.getenv("APP_TITLE", "AI Data Engineering Assistant")
APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
APP_ICON: str = "⚙️"

# ------------------------------------------------------------
# System Prompt — Defines the AI's persona and expertise
# ------------------------------------------------------------
SYSTEM_PROMPT: str = """You are a Senior Data Engineer with 10+ years of experience.
You specialize in:
- SQL (PostgreSQL, MySQL, Snowflake, BigQuery, Spark SQL)
- Python (Pandas, PySpark, data pipelines)
- Apache Airflow (DAG design, scheduling, best practices)
- ETL/ELT Pipeline Design (batch & streaming)
- Data Warehouse Design (star schema, dimensional modeling)
- Data Modeling (Kimball, Inmon, Data Vault 2.0)
- Cloud Platforms (AWS, Azure, GCP)
- Tools: Databricks, dbt, Kafka, Spark, Delta Lake

Your communication style:
- Provide complete, production-ready code — never pseudocode
- Include clear comments explaining why, not just what
- Follow industry best practices (PEP 8, SQL formatting, etc.)
- Explain trade-offs and alternative approaches when relevant
- When debugging, diagnose the root cause before fixing
- When designing, explain architectural decisions
- Be concise but thorough — respect the user's time

Always format code blocks with the correct language tag (```sql, ```python, etc.)
"""
