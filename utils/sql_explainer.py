# ============================================================
# utils/sql_explainer.py
# ============================================================
# Handles the Groq API call for SQL Visual Explainer feature.
# Sends a SQL query and gets back a structured JSON analysis
# containing: execution nodes, edges, walkthrough steps,
# complexity score, warnings, and an optimized rewrite.
#
# Kept separate from groq_client.py because:
#   - Different model parameters (temp=0.1 for structured output)
#   - Different prompt structure (returns JSON, not markdown)
#   - Different error handling (parse errors, schema validation)
# ============================================================

import json
import streamlit as st
from groq import Groq
from config import GROQ_API_KEY
from dataclasses import dataclass
from typing import Optional


# ============================================================
# Data Classes — mirror the JSON schema the AI returns
# ============================================================

@dataclass
class SqlNode:
    id: str
    type: str        # SCAN | JOIN | FILTER | AGGREGATE | SORT | LIMIT | SUBQUERY | PROJECT
    label: str       # e.g. "HASH JOIN"
    target: str      # e.g. "orders ⋈ customers"
    cost: str        # low | medium | high
    explanation: str # plain English
    warning: Optional[str]


@dataclass
class SqlEdge:
    source: str
    target: str


@dataclass
class ComplexityInfo:
    notation: str    # O(1) | O(log n) | O(n) | O(n log n) | O(n²) | O(n³)
    label: str       # e.g. "Quadratic — caution at scale"
    score: int       # 1-10


@dataclass
class SqlWarning:
    severity: str    # info | warning | critical
    message: str
    suggestion: str


@dataclass
class RewriteInfo:
    sql: str
    changes: list[str]
    complexity_after: str


@dataclass
class SqlAnalysis:
    nodes: list[SqlNode]
    edges: list[SqlEdge]
    walkthrough: list[str]
    complexity: ComplexityInfo
    warnings: list[SqlWarning]
    rewrite: RewriteInfo


# ============================================================
# System Prompt — instructs AI to return structured JSON
# ============================================================

EXPLAINER_SYSTEM_PROMPT = """You are a SQL execution plan analyzer.
Given a SQL query, return ONLY valid JSON (no markdown, no explanation, no preamble) with this exact structure:

{
  "nodes": [
    {
      "id": "string (unique, e.g. node_1)",
      "type": "SCAN | JOIN | FILTER | AGGREGATE | SORT | LIMIT | SUBQUERY | PROJECT",
      "label": "string (operation name, e.g. SEQ SCAN, HASH JOIN, INDEX SCAN)",
      "target": "string (table name or expression, e.g. orders or orders ⋈ customers)",
      "cost": "low | medium | high",
      "explanation": "string (plain English, 1-2 sentences what this step does)",
      "warning": "string or null (performance issue if any, else null)"
    }
  ],
  "edges": [
    { "source": "node_id", "target": "node_id" }
  ],
  "walkthrough": [
    "string (one plain English sentence per execution step, in execution order)"
  ],
  "complexity": {
    "notation": "O(1) | O(log n) | O(n) | O(n log n) | O(n²) | O(n³)",
    "label": "string (e.g. Quadratic — caution at scale)",
    "score": 5
  },
  "warnings": [
    {
      "severity": "info | warning | critical",
      "message": "string (short title of the issue)",
      "suggestion": "string (how to fix it)"
    }
  ],
  "rewrite": {
    "sql": "string (the complete optimized SQL query)",
    "changes": ["string (one bullet per change made and why)"],
    "complexity_after": "O(1) | O(log n) | O(n) | O(n log n) | O(n²) | O(n³)"
  }
}

SQL Execution order (bottom to top in tree):
1. FROM → 2. JOIN → 3. WHERE → 4. GROUP BY → 5. HAVING → 6. SELECT → 7. ORDER BY → 8. LIMIT

Node ordering: list nodes in execution order (SCAN/FROM nodes first, PROJECT last).
Edges go FROM the source data TO the consuming operation.
Return ONLY the JSON object. No markdown fences. No explanation."""


# ============================================================
# Cached Groq Client (reuse across reruns)
# ============================================================

@st.cache_resource
def _get_explainer_client() -> Groq:
    return Groq(api_key=GROQ_API_KEY)


# ============================================================
# Main Analysis Function
# ============================================================

def analyze_sql(sql: str) -> SqlAnalysis:
    """
    Sends a SQL query to Groq and returns a structured SqlAnalysis.

    Args:
        sql: The SQL query string to analyze

    Returns:
        SqlAnalysis dataclass with all fields populated

    Raises:
        ValueError: If the AI returns malformed JSON
        RuntimeError: If the Groq API call fails
    """
    client = _get_explainer_client()

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            temperature=0.1,   # Low = consistent structured output
            max_tokens=2000,
            messages=[
                {"role": "system", "content": EXPLAINER_SYSTEM_PROMPT},
                {"role": "user", "content": f"Analyze this SQL query:\n\n{sql}"},
            ],
        )

        raw = response.choices[0].message.content.strip()

        # Strip markdown fences if model wrapped output anyway
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        data = json.loads(raw)

    except json.JSONDecodeError as e:
        raise ValueError(f"AI returned invalid JSON: {e}") from e
    except Exception as e:
        raise RuntimeError(f"Groq API error: {e}") from e

    # Parse nodes
    nodes = [
        SqlNode(
            id=n["id"],
            type=n["type"],
            label=n["label"],
            target=n["target"],
            cost=n["cost"],
            explanation=n["explanation"],
            warning=n.get("warning"),
        )
        for n in data.get("nodes", [])
    ]

    # Parse edges
    edges = [
        SqlEdge(source=e["source"], target=e["target"])
        for e in data.get("edges", [])
    ]

    # Parse complexity
    c = data.get("complexity", {})
    complexity = ComplexityInfo(
        notation=c.get("notation", "O(n)"),
        label=c.get("label", ""),
        score=int(c.get("score", 5)),
    )

    # Parse warnings
    warnings = [
        SqlWarning(
            severity=w["severity"],
            message=w["message"],
            suggestion=w["suggestion"],
        )
        for w in data.get("warnings", [])
    ]

    # Parse rewrite
    r = data.get("rewrite", {})
    rewrite = RewriteInfo(
        sql=r.get("sql", sql),
        changes=r.get("changes", []),
        complexity_after=r.get("complexity_after", complexity.notation),
    )

    return SqlAnalysis(
        nodes=nodes,
        edges=edges,
        walkthrough=data.get("walkthrough", []),
        complexity=complexity,
        warnings=warnings,
        rewrite=rewrite,
    )
