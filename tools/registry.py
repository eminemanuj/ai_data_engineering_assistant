# ============================================================
# tools/registry.py
# ============================================================
# The "specialized tools" system automatically detects what
# the user is asking for and prepends a targeted instruction
# to the AI prompt — making the response much more focused.
#
# How it works:
#   1. User types a message
#   2. detect_tool() checks it against keyword patterns
#   3. If a tool is matched, get_tool_prompt() returns extra
#      instructions that are injected before the user's message
#   4. The AI sees: [system prompt] + [tool prompt] + [user message]
#
# Adding a new tool = adding one entry to TOOLS dict.
# ============================================================

from dataclasses import dataclass
from typing import Optional


@dataclass
class Tool:
    """Represents a single specialized AI tool."""
    name: str               # Display name shown in UI
    icon: str               # Emoji for sidebar/UI
    keywords: list[str]     # Trigger keywords (lowercase)
    prompt: str             # Extra instruction prepended to AI prompt
    description: str        # Short description for UI tooltip


# ============================================================
# Tool Registry — Add new tools here
# ============================================================
TOOLS: dict[str, Tool] = {

    "sql_generator": Tool(
        name="SQL Generator",
        icon="🗄️",
        keywords=["write sql", "generate sql", "create query", "sql query", "select from", "create table", "insert into"],
        prompt=(
            "The user wants you to generate SQL code. "
            "Provide complete, production-ready SQL with: "
            "1) The full query with proper formatting and aliases, "
            "2) Column comments explaining what each does, "
            "3) Sample output rows if helpful, "
            "4) Any indexes or optimizations to consider. "
            "Format: ```sql\\n...\\n```"
        ),
        description="Generates production-ready SQL queries",
    ),

    "sql_optimizer": Tool(
        name="SQL Optimizer",
        icon="⚡",
        keywords=["optimize sql", "slow query", "query performance", "sql performance", "query plan", "explain plan", "index hint"],
        prompt=(
            "The user wants to optimize a SQL query. "
            "Your response must include: "
            "1) Diagnosis: what is causing the slowness, "
            "2) Optimized query with changes highlighted in comments, "
            "3) Explanation of each optimization (indexes, joins, partitioning, etc.), "
            "4) Expected performance improvement. "
            "Always show BEFORE and AFTER queries."
        ),
        description="Diagnoses and optimizes slow SQL queries",
    ),

    "sql_debugger": Tool(
        name="SQL Debugger",
        icon="🔍",
        keywords=["sql error", "sql bug", "fix sql", "sql not working", "syntax error", "sql exception"],
        prompt=(
            "The user has a SQL error. "
            "1) Identify the exact error and root cause, "
            "2) Show the corrected query, "
            "3) Explain what was wrong and why, "
            "4) Suggest how to avoid this error in the future."
        ),
        description="Debugs SQL errors and explains fixes",
    ),

    "python_generator": Tool(
        name="Python Generator",
        icon="🐍",
        keywords=["write python", "python script", "python code", "generate python", "python function", "python class"],
        prompt=(
            "The user wants Python code for data engineering. "
            "Provide: "
            "1) Complete, runnable Python code (no placeholders), "
            "2) PEP 8 compliant with type hints, "
            "3) Docstrings for all functions, "
            "4) Error handling with try/except, "
            "5) Example usage at the bottom. "
            "Format: ```python\\n...\\n```"
        ),
        description="Generates production-ready Python scripts",
    ),

    "pyspark_generator": Tool(
        name="PySpark Generator",
        icon="🔥",
        keywords=["pyspark", "spark job", "spark code", "spark dataframe", "rdd", "spark sql", "apache spark"],
        prompt=(
            "The user wants PySpark code. "
            "Provide: "
            "1) Full PySpark script with SparkSession initialization, "
            "2) Use DataFrames (not RDDs) unless specifically asked, "
            "3) Include partitioning and caching where appropriate, "
            "4) Write/read examples (Parquet preferred), "
            "5) SparkSession.stop() at the end. "
            "Explain any Spark-specific design decisions."
        ),
        description="Generates PySpark jobs and Spark SQL code",
    ),

    "airflow_generator": Tool(
        name="Airflow DAG Generator",
        icon="🌬️",
        keywords=["airflow", "dag", "task", "scheduler", "orchestrat", "pipeline schedule", "cron job"],
        prompt=(
            "The user wants an Apache Airflow DAG. "
            "Provide: "
            "1) Complete DAG file with all imports, "
            "2) Proper default_args with retry logic and alerts, "
            "3) TaskGroup structure for complex pipelines, "
            "4) Idempotent tasks (safe to re-run), "
            "5) SLA settings if appropriate, "
            "6) Comments explaining scheduling and dependency choices. "
            "Use TaskFlow API (@task decorator) for Python tasks."
        ),
        description="Generates Airflow DAGs with best practices",
    ),

    "etl_designer": Tool(
        name="ETL Pipeline Designer",
        icon="🔄",
        keywords=["etl pipeline", "data pipeline", "elt pipeline", "ingestion", "data flow", "extract transform load"],
        prompt=(
            "The user wants to design an ETL/ELT pipeline. "
            "Provide: "
            "1) Architecture diagram (ASCII), "
            "2) Technology recommendations with reasoning, "
            "3) Step-by-step pipeline stages, "
            "4) Error handling and retry strategy, "
            "5) Monitoring and alerting approach, "
            "6) Code skeleton for the most critical components. "
            "Consider: idempotency, scalability, cost, and maintainability."
        ),
        description="Designs end-to-end ETL/ELT pipeline architectures",
    ),

    "warehouse_designer": Tool(
        name="Data Warehouse Designer",
        icon="🏛️",
        keywords=["data warehouse", "dimensional model", "star schema", "snowflake schema", "fact table", "dimension table", "data mart"],
        prompt=(
            "The user wants help designing a data warehouse. "
            "Provide: "
            "1) Recommended schema (star/snowflake/vault), "
            "2) Fact and dimension table definitions with SQL DDL, "
            "3) Grain definition for fact tables, "
            "4) SCD (Slowly Changing Dimension) strategy, "
            "5) Partitioning and clustering recommendations, "
            "6) Query patterns the design supports."
        ),
        description="Designs star/snowflake schemas and data warehouses",
    ),

    "data_modeler": Tool(
        name="Data Modeler",
        icon="📊",
        keywords=["data model", "erd", "entity relationship", "normalize", "denormalize", "data vault", "kimball", "inmon"],
        prompt=(
            "The user wants data modeling help. "
            "Provide: "
            "1) Conceptual/logical model description, "
            "2) Physical model with SQL DDL, "
            "3) Normalization level and trade-offs, "
            "4) Relationships (PK, FK, indexes), "
            "5) Query performance implications."
        ),
        description="Creates data models (ERD, normalized, Data Vault)",
    ),

    "debugger": Tool(
        name="Error Debugger",
        icon="🐛",
        keywords=["error", "exception", "traceback", "bug", "not working", "failing", "crash", "fix this"],
        prompt=(
            "The user has an error to debug. "
            "1) Paste the error message or describe the problem, "
            "2) Diagnose the root cause (not just the symptom), "
            "3) Provide the corrected code, "
            "4) Explain why the error occurred, "
            "5) Suggest defensive coding practices to prevent recurrence."
        ),
        description="Diagnoses and fixes bugs in any data engineering code",
    ),

    "code_reviewer": Tool(
        name="Code Reviewer",
        icon="👁️",
        keywords=["review code", "code review", "check my code", "improve code", "refactor", "best practice"],
        prompt=(
            "The user wants a code review. "
            "Structure your review as: "
            "1) ✅ What's done well (be specific), "
            "2) ⚠️ Issues (bugs, security, performance) — ranked by severity, "
            "3) 💡 Suggestions (style, maintainability, scalability), "
            "4) 🔧 Refactored version of the most critical section. "
            "Be constructive, not nitpicky. Focus on what matters."
        ),
        description="Reviews code for bugs, performance, and best practices",
    ),

    "interview_prep": Tool(
        name="Interview Prep",
        icon="🎯",
        keywords=["interview", "prepare", "practice question", "data engineering interview", "technical interview", "mock interview"],
        prompt=(
            "The user wants data engineering interview preparation. "
            "Provide: "
            "1) Common interview questions for their topic, "
            "2) Model answers with technical depth, "
            "3) Follow-up questions interviewers typically ask, "
            "4) Tips on how to structure answers (STAR method where appropriate), "
            "5) Any SQL/Python/system design exercises relevant to the topic."
        ),
        description="Prepares you for data engineering technical interviews",
    ),

    "project_generator": Tool(
        name="Resume Project Generator",
        icon="🚀",
        keywords=["project idea", "portfolio project", "resume project", "side project", "build something", "project for resume"],
        prompt=(
            "The user wants a data engineering project idea for their resume/portfolio. "
            "Provide: "
            "1) Project title and elevator pitch, "
            "2) Tech stack (tools, technologies) with reasoning, "
            "3) Step-by-step project plan (phases), "
            "4) What recruiters and hiring managers will find impressive about it, "
            "5) GitHub repo structure and README template outline, "
            "6) Stretch goals to make it stand out."
        ),
        description="Generates impressive portfolio project ideas",
    ),
}


# ============================================================
# Tool Detection Logic
# ============================================================

def detect_tool(user_message: str) -> Optional[str]:
    """
    Scans the user's message for keyword patterns and returns
    the matching tool key, or None if no tool matches.

    Uses lowercase comparison — order in TOOLS dict doesn't matter
    since we return on first match (most specific tools first).
    """
    message_lower = user_message.lower()

    for tool_key, tool in TOOLS.items():
        if any(keyword in message_lower for keyword in tool.keywords):
            return tool_key

    return None  # No specialized tool needed — use general assistant


def get_tool(tool_key: Optional[str]) -> Optional[Tool]:
    """Returns the Tool object for a given key, or None."""
    if tool_key is None:
        return None
    return TOOLS.get(tool_key)


def get_tool_prompt(tool_key: Optional[str]) -> str:
    """
    Returns the extra instruction to prepend for the detected tool.
    Returns empty string if no tool matched (general conversation).
    """
    tool = get_tool(tool_key)
    if tool is None:
        return ""
    return tool.prompt


def get_all_tools() -> list[Tool]:
    """Returns all registered tools — used for the sidebar tool list."""
    return list(TOOLS.values())
