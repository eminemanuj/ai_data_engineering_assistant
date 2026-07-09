# ============================================================
# pages/sql_explainer.py
# ============================================================
# SQL Visual Explainer — a full feature page integrated into
# the AI Data Engineering Assistant.
#
# What it does:
#   1. User pastes any SQL query
#   2. Groq/Llama analyzes the execution plan
#   3. Renders 5 panels:
#       - Execution Plan  (step-by-step node breakdown)
#       - Visual Flow     (ASCII execution tree diagram)
#       - Complexity      (Big-O score with color coding)
#       - Warnings        (performance issues with fixes)
#       - Rewrite Lab     (before/after optimized query)
#
# Also receives SQL from the chat page when user clicks
# "🔍 Explain in SQL Explainer" on an assistant message.
# ============================================================

import streamlit as st
from utils.sql_explainer import analyze_sql, SqlAnalysis, SqlNode
from utils.session import (
    get_explainer_sql, clear_explainer_sql, set_active_page
)


# ============================================================
# Node styling maps
# ============================================================

NODE_ICONS = {
    "SCAN":      "⬡",
    "JOIN":      "⋈",
    "FILTER":    "▽",
    "AGGREGATE": "∑",
    "SORT":      "⇅",
    "LIMIT":     "⊡",
    "SUBQUERY":  "◎",
    "PROJECT":   "◈",
}

NODE_COLORS = {
    "SCAN":      "#7F77DD",
    "JOIN":      "#378ADD",
    "FILTER":    "#EF9F27",
    "AGGREGATE": "#1D9E75",
    "SORT":      "#E24B4A",
    "LIMIT":     "#888780",
    "SUBQUERY":  "#D85A30",
    "PROJECT":   "#534AB7",
}

COST_EMOJI = {
    "low":    "🟢",
    "medium": "🟡",
    "high":   "🔴",
}

SEVERITY_EMOJI = {
    "info":     "ℹ️",
    "warning":  "⚠️",
    "critical": "🚨",
}

COMPLEXITY_COLOR = {
    # score 1-3 → green, 4-6 → orange, 7-10 → red
}


EXAMPLE_QUERIES = {
    "Simple SELECT (green)": "SELECT name, email\nFROM users\nWHERE status = 'active'\nORDER BY created_at DESC\nLIMIT 10;",

    "JOIN with aggregation (amber)": (
        "SELECT c.name, COUNT(o.id) AS order_count, SUM(o.total) AS revenue\n"
        "FROM customers c\n"
        "LEFT JOIN orders o ON c.id = o.customer_id\n"
        "WHERE o.created_at > '2024-01-01'\n"
        "GROUP BY c.name\n"
        "ORDER BY revenue DESC\n"
        "LIMIT 20;"
    ),

    "Correlated subquery (red)": (
        "SELECT * FROM orders\n"
        "WHERE customer_id IN (\n"
        "  SELECT id FROM customers\n"
        "  WHERE country = 'IN' AND premium = true\n"
        ");"
    ),

    "Complex multi-join (red)": (
        "SELECT\n"
        "  p.name, p.category,\n"
        "  SUM(oi.quantity * oi.price) AS revenue,\n"
        "  COUNT(DISTINCT o.customer_id) AS unique_buyers,\n"
        "  AVG(r.rating) AS avg_rating\n"
        "FROM products p\n"
        "JOIN order_items oi ON p.id = oi.product_id\n"
        "JOIN orders o ON oi.order_id = o.id\n"
        "LEFT JOIN reviews r ON p.id = r.product_id\n"
        "WHERE o.created_at BETWEEN '2024-01-01' AND '2024-12-31'\n"
        "  AND p.category IN (SELECT DISTINCT category FROM featured_products)\n"
        "GROUP BY p.name, p.category\n"
        "HAVING SUM(oi.quantity * oi.price) > 10000\n"
        "ORDER BY revenue DESC\n"
        "LIMIT 50;"
    ),
}


# ============================================================
# Helper renderers
# ============================================================

def _complexity_score_color(score: int) -> str:
    if score <= 3:
        return "green"
    elif score <= 6:
        return "orange"
    else:
        return "red"


def _render_execution_plan(analysis: SqlAnalysis):
    """Renders the execution plan as a table of operation nodes."""
    st.markdown("#### ⚙️ Execution Plan")
    st.caption("Each row is one operation the database performs, in execution order.")

    for i, node in enumerate(analysis.nodes):
        icon = NODE_ICONS.get(node.type, "◆")
        cost_dot = COST_EMOJI.get(node.cost, "⚪")
        has_warning = bool(node.warning)

        with st.container():
            col_num, col_icon, col_main, col_cost = st.columns([0.5, 0.5, 8, 1])

            with col_num:
                st.markdown(f"**{i+1}**")

            with col_icon:
                st.markdown(f"<span style='font-size:1.3rem;color:{NODE_COLORS.get(node.type, '#888')}'>{icon}</span>", unsafe_allow_html=True)

            with col_main:
                st.markdown(f"**{node.label}** `{node.target}`")
                st.caption(node.explanation)
                if has_warning:
                    st.warning(f"⚠️ {node.warning}")

            with col_cost:
                st.markdown(cost_dot)

        st.divider()


def _build_ascii_tree(nodes: list[SqlNode], edges) -> str:
    """
    Builds a simple ASCII tree showing the execution flow.
    Top = final output, Bottom = source tables.
    """
    # Build parent→children map
    children: dict[str, list[str]] = {n.id: [] for n in nodes}
    parents: dict[str, list[str]] = {n.id: [] for n in nodes}
    node_map = {n.id: n for n in nodes}

    for edge in edges:
        children[edge.source].append(edge.target)
        parents[edge.target].append(edge.source)

    # Roots = nodes with no parents (source tables / scans)
    roots = [n.id for n in nodes if not parents[n.id]]

    # If no edges, just show a flat list
    if not edges:
        lines = []
        for n in nodes:
            icon = NODE_ICONS.get(n.type, "◆")
            cost = COST_EMOJI.get(n.cost, "⚪")
            lines.append(f"{icon} {n.label} [{n.target}] {cost}")
        return "\n".join(lines)

    # Reverse: find the root of the output (no children)
    output_nodes = [n.id for n in nodes if not children[n.id]]

    lines = []

    def render_node(node_id: str, prefix: str = "", is_last: bool = True):
        node = node_map.get(node_id)
        if not node:
            return
        icon = NODE_ICONS.get(node.type, "◆")
        cost = COST_EMOJI.get(node.cost, "⚪")
        connector = "└── " if is_last else "├── "
        warning_flag = " ⚠️" if node.warning else ""
        lines.append(f"{prefix}{connector}{icon} {node.label} [{node.target}] {cost}{warning_flag}")
        child_prefix = prefix + ("    " if is_last else "│   ")
        kids = children[node_id]
        for j, child_id in enumerate(kids):
            render_node(child_id, child_prefix, j == len(kids) - 1)

    # Start from output nodes (top of tree = final result)
    for i, out_id in enumerate(output_nodes):
        render_node(out_id, "", i == len(output_nodes) - 1)

    return "\n".join(lines) if lines else "No execution tree available."


def _render_visual_flow(analysis: SqlAnalysis):
    """Renders the ASCII execution tree."""
    st.markdown("#### 🌳 Visual Execution Flow")
    st.caption("Read top → bottom: final output at top, source tables at bottom.")

    tree_text = _build_ascii_tree(analysis.nodes, analysis.edges)

    # Legend
    legend_cols = st.columns(4)
    legend_items = [
        ("⬡ SCAN", "Read table"),
        ("⋈ JOIN", "Combine tables"),
        ("▽ FILTER", "WHERE clause"),
        ("∑ AGGREGATE", "GROUP BY / SUM"),
        ("⇅ SORT", "ORDER BY"),
        ("⊡ LIMIT", "LIMIT clause"),
        ("◎ SUBQUERY", "Nested query"),
        ("◈ PROJECT", "SELECT columns"),
    ]
    for i, (icon_label, desc) in enumerate(legend_items):
        with legend_cols[i % 4]:
            st.caption(f"{icon_label} — {desc}")

    st.code(tree_text, language=None)


def _render_complexity(analysis: SqlAnalysis):
    """Renders the complexity badge and score."""
    st.markdown("#### 📊 Complexity Analysis")

    score = analysis.complexity.score
    notation = analysis.complexity.notation
    label = analysis.complexity.label
    color = _complexity_score_color(score)

    col_badge, col_score, col_bar = st.columns([2, 1, 3])

    with col_badge:
        st.markdown(f"**Big-O Notation**")
        st.markdown(
            f"<h2 style='color:{color};font-family:monospace;margin:0'>{notation}</h2>",
            unsafe_allow_html=True
        )
        st.caption(label)

    with col_score:
        st.markdown(f"**Score**")
        st.markdown(
            f"<h2 style='color:{color};font-family:monospace;margin:0'>{score}<span style='font-size:1rem;color:gray'>/10</span></h2>",
            unsafe_allow_html=True
        )

    with col_bar:
        st.markdown("**Complexity Scale**")
        st.progress(score / 10)
        scale_cols = st.columns(3)
        with scale_cols[0]:
            st.caption("🟢 1-3 Fast")
        with scale_cols[1]:
            st.caption("🟡 4-6 Medium")
        with scale_cols[2]:
            st.caption("🔴 7-10 Slow")

    # Complexity reference table
    with st.expander("📚 Complexity Reference"):
        st.markdown("""
| Pattern | Complexity | Score | Color |
|---------|------------|-------|-------|
| Simple filter, index lookup | O(log n) | 2 | 🟢 |
| Single table scan | O(n) | 4 | 🟢 |
| Single JOIN with index | O(n log n) | 5 | 🟡 |
| Multiple JOINs | O(n log n) | 6 | 🟡 |
| ORDER BY without index | O(n log n) | 6 | 🟡 |
| Correlated subquery | O(n²) | 8 | 🔴 |
| Nested correlated subqueries | O(n³) | 10 | 🔴 |
        """)


def _render_warnings(analysis: SqlAnalysis):
    """Renders all detected warnings with suggestions."""
    st.markdown("#### ⚠️ Performance Warnings")

    if not analysis.warnings:
        st.success("✅ No performance issues detected. This query looks clean!")
        return

    for w in analysis.warnings:
        emoji = SEVERITY_EMOJI.get(w.severity, "ℹ️")
        if w.severity == "critical":
            st.error(f"{emoji} **{w.message}**\n\n💡 *{w.suggestion}*")
        elif w.severity == "warning":
            st.warning(f"{emoji} **{w.message}**\n\n💡 *{w.suggestion}*")
        else:
            st.info(f"{emoji} **{w.message}**\n\n💡 *{w.suggestion}*")


def _render_rewrite_lab(original_sql: str, analysis: SqlAnalysis):
    """Renders the before/after query rewrite."""
    st.markdown("#### 🔬 Rewrite Lab")
    st.caption("AI-optimized version of your query with explanation of every change.")

    col_before, col_after = st.columns(2)

    with col_before:
        st.markdown("**🔴 Original Query**")
        st.code(original_sql, language="sql")
        st.caption(f"Complexity: `{analysis.complexity.notation}` (score {analysis.complexity.score}/10)")

    with col_after:
        st.markdown("**🟢 Optimized Query**")
        st.code(analysis.rewrite.sql, language="sql")
        st.caption(f"Complexity: `{analysis.rewrite.complexity_after}`")

        if st.button("📋 Copy Optimized Query", use_container_width=True):
            st.code(analysis.rewrite.sql, language="sql")
            st.success("Scroll up and copy from the code block above!")

    # Changes breakdown
    if analysis.rewrite.changes:
        st.markdown("**Changes Made:**")
        for change in analysis.rewrite.changes:
            st.markdown(f"→ {change}")


def _render_walkthrough(analysis: SqlAnalysis):
    """Renders the step-by-step plain English walkthrough."""
    st.markdown("#### 🚶 Step-by-Step Walkthrough")
    st.caption("What the database actually does, in plain English.")

    for i, step in enumerate(analysis.walkthrough):
        st.markdown(f"**{i+1}.** {step}")


# ============================================================
# Main Page Renderer
# ============================================================

def render_sql_explainer():
    """
    Main entry point for the SQL Explainer page.
    Called from app.py when user navigates to this section.
    """
    st.markdown("## 🔍 SQL Visual Explainer")
    st.markdown(
        "Paste any SQL query and get a full **execution plan**, "
        "**complexity analysis**, **performance warnings**, and an "
        "**AI-optimized rewrite** — all in one place."
    )
    st.divider()

    # ── Check if SQL was sent from chat page ─────────────────
    prefilled_sql = get_explainer_sql()
    if prefilled_sql:
        st.info("✨ SQL received from chat! Click **Explain Query** to analyze it.")
        clear_explainer_sql()

    # ── Example query selector ───────────────────────────────
    st.markdown("**Try an example or paste your own:**")
    example_col, _ = st.columns([2, 3])
    with example_col:
        selected_example = st.selectbox(
            "Load example query",
            options=["(paste your own)"] + list(EXAMPLE_QUERIES.keys()),
            label_visibility="collapsed",
        )

    # Determine SQL to show in textarea
    if selected_example != "(paste your own)":
        default_sql = EXAMPLE_QUERIES[selected_example]
    elif prefilled_sql:
        default_sql = prefilled_sql
    else:
        default_sql = EXAMPLE_QUERIES["Correlated subquery (red)"]

    # ── SQL Input ────────────────────────────────────────────
    sql_input = st.text_area(
        "SQL Query",
        value=default_sql,
        height=180,
        placeholder="Paste your SQL query here...",
        label_visibility="collapsed",
    )

    char_count = len(sql_input.strip())
    col_info, col_btn = st.columns([3, 1])
    with col_info:
        st.caption(f"{char_count} characters")
    with col_btn:
        analyze_clicked = st.button(
            "⚡ Explain Query",
            type="primary",
            use_container_width=True,
            disabled=char_count == 0,
        )

    # ── Analysis ─────────────────────────────────────────────
    if analyze_clicked:
        if not sql_input.strip():
            st.error("Please enter a SQL query first.")
            return

        with st.spinner("🧠 Analyzing your query with Llama 3.3-70b..."):
            try:
                analysis = analyze_sql(sql_input.strip())
                st.session_state["sql_explainer_result"] = analysis
                st.session_state["sql_explainer_input"] = sql_input.strip()
            except ValueError as e:
                st.error(f"❌ Parse error: {e}")
                return
            except RuntimeError as e:
                st.error(f"❌ API error: {e}")
                return

    # ── Results ──────────────────────────────────────────────
    analysis: SqlAnalysis = st.session_state.get("sql_explainer_result")
    original_sql: str = st.session_state.get("sql_explainer_input", sql_input)

    if analysis is None:
        # First-time landing — show a hint
        st.divider()
        _render_landing_hint()
        return

    st.divider()

    # Tab layout — same 5 panels as the React version
    tab_plan, tab_flow, tab_complexity, tab_warnings, tab_rewrite = st.tabs([
        "⚙️ Execution Plan",
        "🌳 Visual Flow",
        "📊 Complexity",
        "⚠️ Warnings",
        "🔬 Rewrite Lab",
    ])

    with tab_plan:
        _render_execution_plan(analysis)
        st.divider()
        _render_walkthrough(analysis)

    with tab_flow:
        _render_visual_flow(analysis)

    with tab_complexity:
        _render_complexity(analysis)

    with tab_warnings:
        _render_warnings(analysis)

    with tab_rewrite:
        _render_rewrite_lab(original_sql, analysis)

    # ── Send to Chat button ───────────────────────────────────
    st.divider()
    st.caption("Want to discuss this query with the AI?")
    if st.button("💬 Take this to Chat", use_container_width=False):
        # Pre-fill chat with the optimized query and a question
        from utils.session import prefill_chat_message, set_active_page
        msg = (
            f"Here's my original SQL and the AI-optimized rewrite.\n\n"
            f"**Original:**\n```sql\n{original_sql}\n```\n\n"
            f"**Optimized:**\n```sql\n{analysis.rewrite.sql}\n```\n\n"
            f"Can you explain the optimizations further and suggest any additional improvements?"
        )
        prefill_chat_message(msg)
        set_active_page("chat")
        st.rerun()


def _render_landing_hint():
    """Shown before first analysis — explains what each tab does."""
    col1, col2, col3, col4, col5 = st.columns(5)
    hints = [
        ("⚙️", "Execution Plan", "Every operation the database runs, with cost and explanation"),
        ("🌳", "Visual Flow",    "ASCII execution tree showing how data flows step by step"),
        ("📊", "Complexity",     "Big-O score from O(log n) green to O(n³) red"),
        ("⚠️", "Warnings",       "Performance issues detected, with specific fix suggestions"),
        ("🔬", "Rewrite Lab",    "AI-optimized before/after with every change explained"),
    ]
    for col, (icon, title, desc) in zip([col1, col2, col3, col4, col5], hints):
        with col:
            st.markdown(f"### {icon}")
            st.markdown(f"**{title}**")
            st.caption(desc)
