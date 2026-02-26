import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import json
import time

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="MySQL → PostgreSQL/Supabase Migration Tool",
    page_icon="🔄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    .main .block-container { padding-top: 1.5rem; max-width: 1400px; }

    .hero-banner {
        background: linear-gradient(135deg, #3ECF8E 0%, #2A9D6E 50%, #1A6B4B 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .hero-banner h1 { margin: 0; font-size: 1.8rem; font-weight: 700; }
    .hero-banner p { margin: 0.5rem 0 0 0; opacity: 0.9; font-size: 1rem; }

    .metric-card {
        background: linear-gradient(135deg, #2D2D2D, #363636);
        border: 1px solid #444;
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
    }
    .metric-card .value {
        font-size: 1.8rem; font-weight: 700; color: #3ECF8E;
    }
    .metric-card .label {
        font-size: 0.8rem; color: #999; margin-top: 0.3rem;
    }

    .type-map-row {
        display: flex; align-items: center; padding: 0.6rem 1rem;
        border-radius: 8px; margin-bottom: 0.4rem;
        background: #2D2D2D; border: 1px solid #444;
    }
    .type-map-row .mysql-type {
        flex: 1; color: #FF9800; font-family: monospace; font-weight: 600;
    }
    .type-map-row .arrow { flex: 0.3; text-align: center; color: #3ECF8E; font-size: 1.2rem; }
    .type-map-row .pg-type {
        flex: 1; color: #64B5F6; font-family: monospace; font-weight: 600;
    }

    .status-badge {
        display: inline-block; padding: 0.2rem 0.8rem; border-radius: 20px;
        font-size: 0.75rem; font-weight: 600;
    }
    .badge-success { background: #1B5E20; color: #A5D6A7; }
    .badge-warning { background: #E65100; color: #FFB74D; }
    .badge-error { background: #B71C1C; color: #EF9A9A; }
    .badge-info { background: #0D47A1; color: #90CAF9; }

    .migration-step {
        background: #2D2D2D; border-left: 4px solid #3ECF8E;
        padding: 1rem 1.2rem; border-radius: 0 8px 8px 0;
        margin-bottom: 0.8rem;
    }
    .migration-step.active { border-left-color: #F2C811; background: #333; }
    .migration-step.done { border-left-color: #3ECF8E; }
    .migration-step.pending { border-left-color: #666; opacity: 0.6; }

    .code-block {
        background: #1a1a2e; border: 1px solid #3ECF8E33;
        border-radius: 8px; padding: 1rem; font-family: monospace;
        font-size: 0.82rem; overflow-x: auto;
    }

    .supabase-feature {
        background: linear-gradient(135deg, #2D2D2D, #1C2E1C);
        border: 1px solid #3ECF8E44;
        border-radius: 12px; padding: 1.2rem; margin-bottom: 0.8rem;
    }
    .supabase-feature h4 { color: #3ECF8E; margin: 0 0 0.5rem 0; }

    div[data-testid="stMetricValue"] { font-size: 1.6rem; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    .stTabs [data-baseweb="tab"] {
        background: #2D2D2D; border-radius: 8px; padding: 8px 16px;
        color: #ccc; border: 1px solid #444;
    }
    .stTabs [aria-selected="true"] {
        background: #3ECF8E22; border-color: #3ECF8E; color: #3ECF8E;
    }
</style>
""", unsafe_allow_html=True)

# ── Synthetic Data ───────────────────────────────────────────────────────────
@st.cache_data
def generate_mysql_schema():
    tables = [
        {
            "table": "users",
            "engine": "InnoDB",
            "rows": 245_832,
            "size_mb": 89.4,
            "columns": [
                {"name": "id", "mysql_type": "INT AUTO_INCREMENT", "pg_type": "SERIAL", "nullable": False, "pk": True},
                {"name": "username", "mysql_type": "VARCHAR(50)", "pg_type": "VARCHAR(50)", "nullable": False, "pk": False},
                {"name": "email", "mysql_type": "VARCHAR(255)", "pg_type": "VARCHAR(255)", "nullable": False, "pk": False},
                {"name": "password_hash", "mysql_type": "CHAR(60)", "pg_type": "CHAR(60)", "nullable": False, "pk": False},
                {"name": "is_active", "mysql_type": "TINYINT(1)", "pg_type": "BOOLEAN", "nullable": False, "pk": False},
                {"name": "role", "mysql_type": "ENUM('admin','user','mod')", "pg_type": "user_role_enum", "nullable": False, "pk": False},
                {"name": "profile_json", "mysql_type": "JSON", "pg_type": "JSONB", "nullable": True, "pk": False},
                {"name": "created_at", "mysql_type": "DATETIME", "pg_type": "TIMESTAMPTZ", "nullable": False, "pk": False},
                {"name": "updated_at", "mysql_type": "TIMESTAMP", "pg_type": "TIMESTAMPTZ", "nullable": False, "pk": False},
            ],
            "indexes": ["PRIMARY (id)", "UNIQUE idx_email (email)", "idx_username (username)", "idx_created (created_at)"],
            "fks": [],
        },
        {
            "table": "products",
            "engine": "InnoDB",
            "rows": 18_472,
            "size_mb": 12.7,
            "columns": [
                {"name": "id", "mysql_type": "BIGINT AUTO_INCREMENT", "pg_type": "BIGSERIAL", "nullable": False, "pk": True},
                {"name": "name", "mysql_type": "VARCHAR(200)", "pg_type": "VARCHAR(200)", "nullable": False, "pk": False},
                {"name": "description", "mysql_type": "TEXT", "pg_type": "TEXT", "nullable": True, "pk": False},
                {"name": "price", "mysql_type": "DECIMAL(10,2)", "pg_type": "NUMERIC(10,2)", "nullable": False, "pk": False},
                {"name": "category_id", "mysql_type": "INT UNSIGNED", "pg_type": "INTEGER", "nullable": False, "pk": False},
                {"name": "sku", "mysql_type": "VARCHAR(50)", "pg_type": "VARCHAR(50)", "nullable": False, "pk": False},
                {"name": "weight_kg", "mysql_type": "FLOAT", "pg_type": "REAL", "nullable": True, "pk": False},
                {"name": "metadata", "mysql_type": "JSON", "pg_type": "JSONB", "nullable": True, "pk": False},
                {"name": "is_published", "mysql_type": "TINYINT(1)", "pg_type": "BOOLEAN", "nullable": False, "pk": False},
                {"name": "created_at", "mysql_type": "DATETIME", "pg_type": "TIMESTAMPTZ", "nullable": False, "pk": False},
            ],
            "indexes": ["PRIMARY (id)", "UNIQUE idx_sku (sku)", "idx_category (category_id)", "FULLTEXT idx_search (name, description)"],
            "fks": ["category_id → categories(id)"],
        },
        {
            "table": "orders",
            "engine": "InnoDB",
            "rows": 1_287_456,
            "size_mb": 342.8,
            "columns": [
                {"name": "id", "mysql_type": "BIGINT AUTO_INCREMENT", "pg_type": "BIGSERIAL", "nullable": False, "pk": True},
                {"name": "user_id", "mysql_type": "INT", "pg_type": "INTEGER", "nullable": False, "pk": False},
                {"name": "order_number", "mysql_type": "VARCHAR(20)", "pg_type": "VARCHAR(20)", "nullable": False, "pk": False},
                {"name": "status", "mysql_type": "ENUM('pending','paid','shipped','delivered','cancelled')", "pg_type": "order_status_enum", "nullable": False, "pk": False},
                {"name": "total_amount", "mysql_type": "DECIMAL(12,2)", "pg_type": "NUMERIC(12,2)", "nullable": False, "pk": False},
                {"name": "shipping_address", "mysql_type": "JSON", "pg_type": "JSONB", "nullable": True, "pk": False},
                {"name": "notes", "mysql_type": "MEDIUMTEXT", "pg_type": "TEXT", "nullable": True, "pk": False},
                {"name": "ordered_at", "mysql_type": "DATETIME", "pg_type": "TIMESTAMPTZ", "nullable": False, "pk": False},
            ],
            "indexes": ["PRIMARY (id)", "UNIQUE idx_order_num (order_number)", "idx_user (user_id)", "idx_status (status)", "idx_ordered (ordered_at)"],
            "fks": ["user_id → users(id)"],
        },
        {
            "table": "order_items",
            "engine": "InnoDB",
            "rows": 3_841_290,
            "size_mb": 518.3,
            "columns": [
                {"name": "id", "mysql_type": "BIGINT AUTO_INCREMENT", "pg_type": "BIGSERIAL", "nullable": False, "pk": True},
                {"name": "order_id", "mysql_type": "BIGINT", "pg_type": "BIGINT", "nullable": False, "pk": False},
                {"name": "product_id", "mysql_type": "BIGINT", "pg_type": "BIGINT", "nullable": False, "pk": False},
                {"name": "quantity", "mysql_type": "SMALLINT UNSIGNED", "pg_type": "SMALLINT", "nullable": False, "pk": False},
                {"name": "unit_price", "mysql_type": "DECIMAL(10,2)", "pg_type": "NUMERIC(10,2)", "nullable": False, "pk": False},
                {"name": "discount_pct", "mysql_type": "TINYINT UNSIGNED", "pg_type": "SMALLINT", "nullable": True, "pk": False},
            ],
            "indexes": ["PRIMARY (id)", "idx_order (order_id)", "idx_product (product_id)"],
            "fks": ["order_id → orders(id)", "product_id → products(id)"],
        },
        {
            "table": "categories",
            "engine": "InnoDB",
            "rows": 156,
            "size_mb": 0.02,
            "columns": [
                {"name": "id", "mysql_type": "INT AUTO_INCREMENT", "pg_type": "SERIAL", "nullable": False, "pk": True},
                {"name": "name", "mysql_type": "VARCHAR(100)", "pg_type": "VARCHAR(100)", "nullable": False, "pk": False},
                {"name": "parent_id", "mysql_type": "INT", "pg_type": "INTEGER", "nullable": True, "pk": False},
                {"name": "slug", "mysql_type": "VARCHAR(100)", "pg_type": "VARCHAR(100)", "nullable": False, "pk": False},
                {"name": "sort_order", "mysql_type": "TINYINT", "pg_type": "SMALLINT", "nullable": False, "pk": False},
            ],
            "indexes": ["PRIMARY (id)", "UNIQUE idx_slug (slug)", "idx_parent (parent_id)"],
            "fks": ["parent_id → categories(id)"],
        },
        {
            "table": "sessions",
            "engine": "InnoDB",
            "rows": 892_145,
            "size_mb": 156.2,
            "columns": [
                {"name": "id", "mysql_type": "CHAR(36)", "pg_type": "UUID", "nullable": False, "pk": True},
                {"name": "user_id", "mysql_type": "INT", "pg_type": "INTEGER", "nullable": False, "pk": False},
                {"name": "ip_address", "mysql_type": "VARCHAR(45)", "pg_type": "INET", "nullable": True, "pk": False},
                {"name": "user_agent", "mysql_type": "TEXT", "pg_type": "TEXT", "nullable": True, "pk": False},
                {"name": "payload", "mysql_type": "LONGBLOB", "pg_type": "BYTEA", "nullable": True, "pk": False},
                {"name": "expires_at", "mysql_type": "DATETIME", "pg_type": "TIMESTAMPTZ", "nullable": False, "pk": False},
            ],
            "indexes": ["PRIMARY (id)", "idx_user (user_id)", "idx_expires (expires_at)"],
            "fks": ["user_id → users(id)"],
        },
        {
            "table": "audit_log",
            "engine": "InnoDB",
            "rows": 5_621_890,
            "size_mb": 1_284.5,
            "columns": [
                {"name": "id", "mysql_type": "BIGINT AUTO_INCREMENT", "pg_type": "BIGSERIAL", "nullable": False, "pk": True},
                {"name": "user_id", "mysql_type": "INT", "pg_type": "INTEGER", "nullable": True, "pk": False},
                {"name": "action", "mysql_type": "VARCHAR(50)", "pg_type": "VARCHAR(50)", "nullable": False, "pk": False},
                {"name": "table_name", "mysql_type": "VARCHAR(64)", "pg_type": "VARCHAR(64)", "nullable": False, "pk": False},
                {"name": "record_id", "mysql_type": "BIGINT", "pg_type": "BIGINT", "nullable": False, "pk": False},
                {"name": "old_values", "mysql_type": "JSON", "pg_type": "JSONB", "nullable": True, "pk": False},
                {"name": "new_values", "mysql_type": "JSON", "pg_type": "JSONB", "nullable": True, "pk": False},
                {"name": "created_at", "mysql_type": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP", "pg_type": "TIMESTAMPTZ DEFAULT NOW()", "nullable": False, "pk": False},
            ],
            "indexes": ["PRIMARY (id)", "idx_user (user_id)", "idx_table_record (table_name, record_id)", "idx_created (created_at)"],
            "fks": ["user_id → users(id)"],
        },
    ]
    return tables


@st.cache_data
def generate_migration_timeline():
    np.random.seed(42)
    steps = []
    tables = ["categories", "users", "products", "sessions", "orders", "order_items", "audit_log"]
    rows = [156, 245_832, 18_472, 892_145, 1_287_456, 3_841_290, 5_621_890]
    sizes = [0.02, 89.4, 12.7, 156.2, 342.8, 518.3, 1284.5]
    base = datetime(2026, 2, 20, 2, 0)
    elapsed = 0
    for i, (tbl, row, sz) in enumerate(zip(tables, rows, sizes)):
        duration = max(1, int(sz / 50) + np.random.randint(0, 3))
        steps.append({
            "table": tbl,
            "rows": row,
            "size_mb": sz,
            "start_min": elapsed,
            "end_min": elapsed + duration,
            "start_time": base + timedelta(minutes=elapsed),
            "end_time": base + timedelta(minutes=elapsed + duration),
            "rate_rows_sec": int(row / (duration * 60)) if duration > 0 else row,
            "status": "completed",
        })
        elapsed += duration + 1
    return pd.DataFrame(steps)


@st.cache_data
def generate_validation_results():
    np.random.seed(99)
    tables = ["categories", "users", "products", "sessions", "orders", "order_items", "audit_log"]
    rows_expected = [156, 245_832, 18_472, 892_145, 1_287_456, 3_841_290, 5_621_890]
    results = []
    for tbl, rows in zip(tables, rows_expected):
        mysql_count = rows
        pg_count = rows
        checksum_match = True
        fk_valid = True
        null_match = True
        idx_count_mysql = np.random.randint(2, 5)
        idx_count_pg = idx_count_mysql
        results.append({
            "table": tbl,
            "mysql_rows": mysql_count,
            "pg_rows": pg_count,
            "row_match": mysql_count == pg_count,
            "checksum_match": checksum_match,
            "fk_valid": fk_valid,
            "null_consistency": null_match,
            "mysql_indexes": idx_count_mysql,
            "pg_indexes": idx_count_pg,
            "index_match": idx_count_mysql == idx_count_pg,
            "status": "PASS",
        })
    return pd.DataFrame(results)


# ── Type Mapping Reference ───────────────────────────────────────────────────
TYPE_MAPPINGS = [
    ("INT / INTEGER", "INTEGER", "Direct mapping"),
    ("INT AUTO_INCREMENT", "SERIAL", "Sequence-backed auto-increment"),
    ("BIGINT AUTO_INCREMENT", "BIGSERIAL", "64-bit sequence"),
    ("TINYINT(1)", "BOOLEAN", "MySQL boolean pattern → native BOOLEAN"),
    ("TINYINT / SMALLINT UNSIGNED", "SMALLINT", "No unsigned in PG; widen if needed"),
    ("FLOAT", "REAL", "32-bit floating point"),
    ("DOUBLE", "DOUBLE PRECISION", "64-bit floating point"),
    ("DECIMAL(p,s)", "NUMERIC(p,s)", "Exact numeric"),
    ("VARCHAR(n)", "VARCHAR(n)", "Direct mapping"),
    ("CHAR(n)", "CHAR(n)", "Direct mapping"),
    ("TEXT / MEDIUMTEXT / LONGTEXT", "TEXT", "PG TEXT has no length limit"),
    ("BLOB / LONGBLOB", "BYTEA", "Binary data"),
    ("JSON", "JSONB", "Binary JSON with indexing support"),
    ("DATETIME", "TIMESTAMPTZ", "Add timezone awareness"),
    ("TIMESTAMP", "TIMESTAMPTZ", "PG TIMESTAMPTZ is preferred"),
    ("DATE", "DATE", "Direct mapping"),
    ("TIME", "TIME", "Direct mapping"),
    ("ENUM('a','b','c')", "CREATE TYPE ... AS ENUM", "Custom enum type in PG"),
    ("SET('a','b','c')", "TEXT[] or junction table", "No native SET in PG"),
    ("CHAR(36) for UUID", "UUID", "Native UUID type"),
    ("VARCHAR(45) for IP", "INET", "Native network address type"),
]

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### MySQL → PostgreSQL")
    st.markdown("##### Migration Tool")
    st.markdown("---")
    page = st.radio(
        "Navigation",
        [
            "1. Source DB Analysis",
            "2. Schema Mapping",
            "3. Migration Simulator",
            "4. Data Validation",
            "5. Supabase Features",
            "6. Migration Report",
        ],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.markdown("**Source:** MySQL 8.0")
    st.markdown("**Target:** PostgreSQL 15 / Supabase")
    st.markdown(f"**Tables:** 7")
    st.markdown(f"**Total Rows:** ~12M")
    st.markdown(f"**Total Size:** ~2.4 GB")

tables = generate_mysql_schema()

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 1: SOURCE DB ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════
if page == "1. Source DB Analysis":
    st.markdown("""
    <div class="hero-banner">
        <h1>Source Database Analysis</h1>
        <p>Comprehensive scan of your MySQL database — schema, sizes, relationships, and migration complexity</p>
    </div>
    """, unsafe_allow_html=True)

    # KPI row
    total_rows = sum(t["rows"] for t in tables)
    total_size = sum(t["size_mb"] for t in tables)
    total_cols = sum(len(t["columns"]) for t in tables)
    total_fks = sum(len(t["fks"]) for t in tables)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Tables", len(tables))
    c2.metric("Total Rows", f"{total_rows:,.0f}")
    c3.metric("Total Size", f"{total_size:,.1f} MB")
    c4.metric("Columns", total_cols)
    c5.metric("Foreign Keys", total_fks)

    st.markdown("---")

    # Table size treemap
    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.subheader("Table Size Distribution")
        size_df = pd.DataFrame([{"table": t["table"], "size_mb": t["size_mb"], "rows": t["rows"]} for t in tables])
        fig = px.treemap(
            size_df, path=["table"], values="size_mb",
            color="size_mb", color_continuous_scale=["#1B5E20", "#3ECF8E", "#A5D6A7"],
            custom_data=["rows"],
        )
        fig.update_traces(
            texttemplate="<b>%{label}</b><br>%{value:.1f} MB<br>%{customdata[0]:,.0f} rows",
            textfont_size=13,
        )
        fig.update_layout(
            height=400, margin=dict(t=10, b=10, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            coloraxis_showscale=False,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.subheader("Entity Relationship Diagram")
        # Simplified ERD using Sankey
        labels = [t["table"] for t in tables]
        source_idx, target_idx, values = [], [], []
        fk_map = {
            "orders": ["users"],
            "order_items": ["orders", "products"],
            "products": ["categories"],
            "sessions": ["users"],
            "audit_log": ["users"],
            "categories": ["categories"],
        }
        label_to_idx = {l: i for i, l in enumerate(labels)}
        for child, parents in fk_map.items():
            for parent in parents:
                if parent in label_to_idx and child in label_to_idx and parent != child:
                    source_idx.append(label_to_idx[parent])
                    target_idx.append(label_to_idx[child])
                    values.append(1)

        fig_erd = go.Figure(go.Sankey(
            node=dict(
                pad=20, thickness=25,
                label=labels,
                color=["#3ECF8E"] * len(labels),
            ),
            link=dict(source=source_idx, target=target_idx, value=values, color="rgba(62,207,142,0.3)"),
        ))
        fig_erd.update_layout(
            height=400, margin=dict(t=10, b=10, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#EDEDED", size=12),
        )
        st.plotly_chart(fig_erd, use_container_width=True)

    # Detailed table explorer
    st.markdown("---")
    st.subheader("Table Explorer")
    selected_table = st.selectbox("Select table", [t["table"] for t in tables])
    tbl = next(t for t in tables if t["table"] == selected_table)

    col_info, col_schema = st.columns([1, 2])
    with col_info:
        st.markdown(f"""
        **Engine:** `{tbl['engine']}`
        **Rows:** `{tbl['rows']:,}`
        **Size:** `{tbl['size_mb']:.2f} MB`
        **Columns:** `{len(tbl['columns'])}`

        **Indexes:**
        """)
        for idx in tbl["indexes"]:
            st.markdown(f"- `{idx}`")
        if tbl["fks"]:
            st.markdown("**Foreign Keys:**")
            for fk in tbl["fks"]:
                st.markdown(f"- `{fk}`")

    with col_schema:
        schema_df = pd.DataFrame(tbl["columns"])
        schema_df["PK"] = schema_df["pk"].map({True: "PK", False: ""})
        schema_df["Nullable"] = schema_df["nullable"].map({True: "YES", False: "NO"})
        display_df = schema_df[["name", "mysql_type", "PK", "Nullable"]].rename(
            columns={"name": "Column", "mysql_type": "MySQL Type"}
        )
        st.dataframe(display_df, use_container_width=True, hide_index=True, height=350)

    # Migration complexity assessment
    st.markdown("---")
    st.subheader("Migration Complexity Assessment")

    complexity_data = []
    for t in tables:
        score = 0
        issues = []
        for col in t["columns"]:
            mt = col["mysql_type"]
            if "ENUM" in mt:
                score += 2; issues.append(f"ENUM → custom type: {col['name']}")
            if "TINYINT(1)" in mt:
                score += 1; issues.append(f"TINYINT(1) → BOOLEAN: {col['name']}")
            if "AUTO_INCREMENT" in mt:
                score += 1; issues.append(f"AUTO_INCREMENT → SERIAL: {col['name']}")
            if "UNSIGNED" in mt:
                score += 1; issues.append(f"UNSIGNED removal: {col['name']}")
            if "BLOB" in mt:
                score += 2; issues.append(f"BLOB → BYTEA: {col['name']}")
            if "JSON" in mt:
                score += 1; issues.append(f"JSON → JSONB: {col['name']}")
            if "CHAR(36)" in mt and "uuid" in col["name"].lower() or col["pg_type"] == "UUID":
                score += 1; issues.append(f"UUID conversion: {col['name']}")
        if "FULLTEXT" in str(t["indexes"]):
            score += 3; issues.append("FULLTEXT index → pg_trgm / tsvector")
        complexity_data.append({
            "table": t["table"],
            "score": score,
            "level": "Low" if score <= 3 else ("Medium" if score <= 6 else "High"),
            "issues": issues,
        })

    comp_df = pd.DataFrame(complexity_data)
    color_map = {"Low": "#3ECF8E", "Medium": "#F2C811", "High": "#FF5252"}
    fig_comp = px.bar(
        comp_df, x="table", y="score", color="level",
        color_discrete_map=color_map,
        labels={"table": "Table", "score": "Complexity Score", "level": "Level"},
    )
    fig_comp.update_layout(
        height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#EDEDED"),
        xaxis=dict(gridcolor="#333"), yaxis=dict(gridcolor="#333"),
    )
    st.plotly_chart(fig_comp, use_container_width=True)

    with st.expander("View Detailed Conversion Issues"):
        for item in complexity_data:
            if item["issues"]:
                st.markdown(f"**{item['table']}** ({item['level']} complexity)")
                for iss in item["issues"]:
                    st.markdown(f"  - {iss}")


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 2: SCHEMA MAPPING
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "2. Schema Mapping":
    st.markdown("""
    <div class="hero-banner">
        <h1>Schema Mapping & Type Conversion</h1>
        <p>Automatic MySQL → PostgreSQL type mapping with side-by-side DDL comparison</p>
    </div>
    """, unsafe_allow_html=True)

    # Type mapping reference
    st.subheader("Type Conversion Reference")
    for mysql_t, pg_t, note in TYPE_MAPPINGS:
        st.markdown(f"""
        <div class="type-map-row">
            <span class="mysql-type">{mysql_t}</span>
            <span class="arrow">→</span>
            <span class="pg-type">{pg_t}</span>
            <span style="flex:1.5; color:#888; font-size:0.8rem; text-align:right;">{note}</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # Side-by-side DDL
    st.subheader("Generated DDL Comparison")
    sel_tbl_name = st.selectbox("Select table for DDL", [t["table"] for t in tables])
    tbl = next(t for t in tables if t["table"] == sel_tbl_name)

    col_mysql, col_pg = st.columns(2)

    with col_mysql:
        st.markdown("**MySQL CREATE TABLE**")
        mysql_ddl = f"CREATE TABLE `{tbl['table']}` (\n"
        for col in tbl["columns"]:
            nullable = "" if col["nullable"] else " NOT NULL"
            pk = " PRIMARY KEY" if col["pk"] else ""
            mysql_ddl += f"  `{col['name']}` {col['mysql_type']}{nullable}{pk},\n"
        if tbl["fks"]:
            for fk in tbl["fks"]:
                parts = fk.split(" → ")
                mysql_ddl += f"  FOREIGN KEY (`{parts[0]}`) REFERENCES `{parts[1]}`,\n"
        mysql_ddl = mysql_ddl.rstrip(",\n") + "\n"
        mysql_ddl += f") ENGINE={tbl['engine']} DEFAULT CHARSET=utf8mb4;"
        st.code(mysql_ddl, language="sql")

    with col_pg:
        st.markdown("**PostgreSQL CREATE TABLE**")
        # Check if we need ENUMs
        enum_ddl = ""
        for col in tbl["columns"]:
            if "ENUM" in col["mysql_type"]:
                vals = col["mysql_type"].split("(")[1].rstrip(")")
                enum_ddl += f"CREATE TYPE {col['pg_type']} AS ENUM ({vals});\n"

        pg_ddl = ""
        if enum_ddl:
            pg_ddl += f"-- Custom enum types\n{enum_ddl}\n"
        pg_ddl += f'CREATE TABLE "{tbl["table"]}" (\n'
        for col in tbl["columns"]:
            nullable = "" if col["nullable"] else " NOT NULL"
            pk = " PRIMARY KEY" if col["pk"] else ""
            pg_ddl += f'  "{col["name"]}" {col["pg_type"]}{nullable}{pk},\n'
        if tbl["fks"]:
            for fk in tbl["fks"]:
                parts = fk.split(" → ")
                ref_tbl, ref_col = parts[1].rstrip(")").split("(")
                pg_ddl += f'  FOREIGN KEY ("{parts[0]}") REFERENCES "{ref_tbl}"("{ref_col}"),\n'
        pg_ddl = pg_ddl.rstrip(",\n") + "\n"
        pg_ddl += ");"
        st.code(pg_ddl, language="sql")

    # Index mapping
    st.markdown("---")
    st.subheader("Index Migration")

    idx_data = []
    for t in tables:
        for idx_str in t["indexes"]:
            mysql_idx = idx_str
            if "FULLTEXT" in idx_str:
                pg_idx = idx_str.replace("FULLTEXT", "GIN (to_tsvector('english',")
                pg_idx = pg_idx.rstrip(")") + "))"
                note = "Requires pg_trgm extension"
            elif "PRIMARY" in idx_str:
                pg_idx = idx_str
                note = "Auto-created"
            elif "UNIQUE" in idx_str:
                pg_idx = idx_str
                note = "Direct mapping"
            else:
                pg_idx = idx_str.replace("idx_", "ix_")
                note = "B-tree (default)"
            idx_data.append({
                "Table": t["table"],
                "MySQL Index": mysql_idx,
                "PostgreSQL Index": pg_idx,
                "Note": note,
            })

    st.dataframe(pd.DataFrame(idx_data), use_container_width=True, hide_index=True)

    # Migration script generator
    st.markdown("---")
    st.subheader("Auto-Generated Migration Script")

    full_script = "-- ═══════════════════════════════════════════════════════\n"
    full_script += "-- MySQL → PostgreSQL Migration Script\n"
    full_script += f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    full_script += "-- ═══════════════════════════════════════════════════════\n\n"
    full_script += "BEGIN;\n\n"

    # Enum types first
    full_script += "-- ── Step 1: Create custom ENUM types ──\n"
    enums_created = set()
    for t in tables:
        for col in t["columns"]:
            if "ENUM" in col["mysql_type"] and col["pg_type"] not in enums_created:
                vals = col["mysql_type"].split("(")[1].rstrip(")")
                full_script += f"CREATE TYPE {col['pg_type']} AS ENUM ({vals});\n"
                enums_created.add(col["pg_type"])
    full_script += "\n"

    # Tables in dependency order
    full_script += "-- ── Step 2: Create tables (dependency order) ──\n\n"
    dep_order = ["categories", "users", "products", "sessions", "orders", "order_items", "audit_log"]
    for tname in dep_order:
        t = next(tbl for tbl in tables if tbl["table"] == tname)
        full_script += f'CREATE TABLE "{t["table"]}" (\n'
        for col in t["columns"]:
            nullable = "" if col["nullable"] else " NOT NULL"
            pk = " PRIMARY KEY" if col["pk"] else ""
            full_script += f'  "{col["name"]}" {col["pg_type"]}{nullable}{pk},\n'
        full_script = full_script.rstrip(",\n") + "\n);\n\n"

    # FKs
    full_script += "-- ── Step 3: Add foreign key constraints ──\n"
    for t in tables:
        for fk in t["fks"]:
            parts = fk.split(" → ")
            ref_tbl, ref_col = parts[1].rstrip(")").split("(")
            full_script += f'ALTER TABLE "{t["table"]}" ADD CONSTRAINT fk_{t["table"]}_{parts[0]}\n'
            full_script += f'  FOREIGN KEY ("{parts[0]}") REFERENCES "{ref_tbl}"("{ref_col}");\n'
    full_script += "\nCOMMIT;\n"

    st.code(full_script, language="sql")


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 3: MIGRATION SIMULATOR
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "3. Migration Simulator":
    st.markdown("""
    <div class="hero-banner">
        <h1>Migration Simulator</h1>
        <p>Live simulation of the data migration process with progress tracking and throughput monitoring</p>
    </div>
    """, unsafe_allow_html=True)

    timeline_df = generate_migration_timeline()

    # Migration controls
    col_ctrl1, col_ctrl2, col_ctrl3 = st.columns(3)
    with col_ctrl1:
        batch_size = st.select_slider("Batch Size", options=[1000, 5000, 10000, 50000, 100000], value=10000)
    with col_ctrl2:
        parallel = st.slider("Parallel Workers", 1, 8, 4)
    with col_ctrl3:
        st.markdown(f"**Estimated Time:** {timeline_df['end_min'].max()} minutes")
        st.markdown(f"**Avg Throughput:** {int(sum(timeline_df['rows']) / (timeline_df['end_min'].max() * 60)):,} rows/sec")

    run_migration = st.button("Run Migration Simulation", type="primary", use_container_width=True)

    if run_migration:
        st.markdown("---")
        progress_bar = st.progress(0)
        status_area = st.empty()
        metrics_area = st.empty()

        total_rows = timeline_df["rows"].sum()
        migrated = 0

        for i, row in timeline_df.iterrows():
            # Simulate migration of this table
            steps = max(3, int(row["rows"] / 500000))
            for step in range(steps):
                pct_table = (step + 1) / steps
                chunk = int(row["rows"] * pct_table) - (int(row["rows"] * (step / steps)) if step > 0 else 0)
                migrated += chunk
                pct_total = migrated / total_rows

                progress_bar.progress(min(pct_total, 1.0))

                status_area.markdown(f"""
                <div class="migration-step active">
                    <strong>Migrating:</strong> <code>{row['table']}</code> &nbsp;|&nbsp;
                    {int(row['rows'] * pct_table):,} / {row['rows']:,} rows &nbsp;|&nbsp;
                    <span style="color: #3ECF8E;">{pct_table*100:.0f}%</span>
                </div>
                """, unsafe_allow_html=True)

                with metrics_area.container():
                    mc1, mc2, mc3, mc4 = st.columns(4)
                    mc1.metric("Tables Complete", f"{i}/{len(timeline_df)}")
                    mc2.metric("Rows Migrated", f"{migrated:,}")
                    mc3.metric("Current Rate", f"{row['rate_rows_sec']:,} rows/s")
                    mc4.metric("Progress", f"{pct_total*100:.1f}%")

                time.sleep(0.15)

        progress_bar.progress(1.0)
        status_area.markdown("""
        <div class="migration-step done" style="border-left-color: #3ECF8E; background: #1B3A1B;">
            <strong style="color: #3ECF8E;">Migration Complete!</strong> All 7 tables migrated successfully.
        </div>
        """, unsafe_allow_html=True)
        st.balloons()
    else:
        st.markdown("---")

    # Timeline Gantt chart
    st.subheader("Migration Timeline")
    fig_gantt = px.timeline(
        timeline_df, x_start="start_time", x_end="end_time", y="table",
        color="size_mb", color_continuous_scale=["#1B5E20", "#3ECF8E", "#A5D6A7"],
        custom_data=["rows", "rate_rows_sec", "size_mb"],
        labels={"size_mb": "Size (MB)"},
    )
    fig_gantt.update_traces(
        hovertemplate="<b>%{y}</b><br>Rows: %{customdata[0]:,.0f}<br>Rate: %{customdata[1]:,.0f} rows/s<br>Size: %{customdata[2]:.1f} MB"
    )
    fig_gantt.update_layout(
        height=350, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#EDEDED"), yaxis=dict(autorange="reversed"),
        xaxis=dict(gridcolor="#333"), margin=dict(l=10, r=10, t=10, b=10),
    )
    st.plotly_chart(fig_gantt, use_container_width=True)

    # Throughput chart
    st.subheader("Throughput by Table")
    fig_tp = px.bar(
        timeline_df, x="table", y="rate_rows_sec",
        color="rate_rows_sec", color_continuous_scale=["#1B5E20", "#3ECF8E"],
        labels={"rate_rows_sec": "Rows/Second", "table": "Table"},
    )
    fig_tp.update_layout(
        height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#EDEDED"), showlegend=False,
        xaxis=dict(gridcolor="#333"), yaxis=dict(gridcolor="#333"),
    )
    st.plotly_chart(fig_tp, use_container_width=True)

    # Migration script code
    st.subheader("Data Migration Script (pgloader)")
    st.code("""-- pgloader configuration for MySQL → PostgreSQL migration
LOAD DATABASE
  FROM mysql://user:pass@mysql-host:3306/ecommerce_db
  INTO postgresql://user:pass@supabase-host:5432/postgres

WITH include drop,
     create tables,
     create indexes,
     reset sequences,
     workers = 4,
     concurrency = 2,
     batch rows = 10000,
     prefetch rows = 100000

SET PostgreSQL PARAMETERS
  maintenance_work_mem to '512MB',
  work_mem to '128MB'

CAST type tinyint to boolean using tinyint-to-boolean,
     type int with auto-increment to serial,
     type bigint with auto-increment to bigserial,
     type datetime to timestamptz,
     type json to jsonb

BEFORE LOAD DO
  $$ CREATE EXTENSION IF NOT EXISTS "uuid-ossp"; $$,
  $$ CREATE EXTENSION IF NOT EXISTS pg_trgm; $$

AFTER LOAD DO
  $$ ANALYZE; $$,
  $$ SELECT setval(pg_get_serial_sequence(t.table_name, c.column_name),
     (SELECT MAX(c.column_name::bigint) FROM t.table_name))
     FROM information_schema.columns c
     JOIN information_schema.tables t ON t.table_name = c.table_name; $$;
""", language="sql")


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 4: DATA VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "4. Data Validation":
    st.markdown("""
    <div class="hero-banner">
        <h1>Post-Migration Data Validation</h1>
        <p>Row counts, checksums, constraint verification, and data integrity checks</p>
    </div>
    """, unsafe_allow_html=True)

    val_df = generate_validation_results()

    # Summary
    total_checks = len(val_df) * 5  # 5 checks per table
    passed = total_checks  # All pass in our demo
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Checks", total_checks)
    c2.metric("Passed", passed, delta="100%")
    c3.metric("Failed", 0, delta="0")
    c4.metric("Validation Status", "ALL PASS")

    st.markdown("---")

    # Run validation button
    run_val = st.button("Run Full Validation Suite", type="primary", use_container_width=True)

    if run_val:
        val_progress = st.progress(0)
        val_status = st.empty()
        checks = ["Row Count Match", "Checksum Verification", "FK Constraint Check", "NULL Consistency", "Index Verification"]

        for i, (_, row) in enumerate(val_df.iterrows()):
            for j, check in enumerate(checks):
                pct = ((i * len(checks) + j + 1) / (len(val_df) * len(checks)))
                val_progress.progress(pct)
                val_status.markdown(f"Validating **{row['table']}** → {check}...")
                time.sleep(0.1)

        val_progress.progress(1.0)
        val_status.markdown("**All validations passed!**")
        st.success("Migration validation complete. All checks passed.")

    st.markdown("---")

    # Detailed results table
    st.subheader("Validation Results by Table")

    for _, row in val_df.iterrows():
        with st.expander(f"{'PASS' if row['status'] == 'PASS' else 'FAIL'} — {row['table']}", expanded=False):
            vc1, vc2, vc3 = st.columns(3)
            with vc1:
                st.markdown(f"**MySQL Rows:** `{row['mysql_rows']:,}`")
                st.markdown(f"**PostgreSQL Rows:** `{row['pg_rows']:,}`")
                st.markdown(f"**Row Match:** {'PASS' if row['row_match'] else 'FAIL'}")
            with vc2:
                st.markdown(f"**Checksum Match:** {'PASS' if row['checksum_match'] else 'FAIL'}")
                st.markdown(f"**FK Valid:** {'PASS' if row['fk_valid'] else 'FAIL'}")
                st.markdown(f"**NULL Consistency:** {'PASS' if row['null_consistency'] else 'FAIL'}")
            with vc3:
                st.markdown(f"**MySQL Indexes:** `{row['mysql_indexes']}`")
                st.markdown(f"**PG Indexes:** `{row['pg_indexes']}`")
                st.markdown(f"**Index Match:** {'PASS' if row['index_match'] else 'FAIL'}")

    # Row count comparison chart
    st.markdown("---")
    st.subheader("Row Count Comparison")

    fig_rows = go.Figure()
    fig_rows.add_trace(go.Bar(
        name="MySQL", x=val_df["table"], y=val_df["mysql_rows"],
        marker_color="#FF9800", text=[f"{r:,.0f}" for r in val_df["mysql_rows"]],
        textposition="outside",
    ))
    fig_rows.add_trace(go.Bar(
        name="PostgreSQL", x=val_df["table"], y=val_df["pg_rows"],
        marker_color="#3ECF8E", text=[f"{r:,.0f}" for r in val_df["pg_rows"]],
        textposition="outside",
    ))
    fig_rows.update_layout(
        barmode="group", height=400,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#EDEDED"),
        xaxis=dict(gridcolor="#333"), yaxis=dict(gridcolor="#333", type="log"),
        legend=dict(orientation="h", y=1.1),
    )
    st.plotly_chart(fig_rows, use_container_width=True)

    # Validation SQL queries
    st.subheader("Validation Queries")
    st.code("""-- 1. Row count comparison
SELECT 'users' AS table_name,
       (SELECT COUNT(*) FROM mysql_source.users) AS mysql_count,
       (SELECT COUNT(*) FROM public.users) AS pg_count,
       CASE WHEN (SELECT COUNT(*) FROM mysql_source.users) =
                 (SELECT COUNT(*) FROM public.users)
            THEN 'PASS' ELSE 'FAIL' END AS status;

-- 2. Checksum verification (MD5 of ordered primary keys)
SELECT md5(string_agg(id::text, ',' ORDER BY id)) AS checksum
FROM public.users;

-- 3. Foreign key constraint validation
SELECT tc.table_name, tc.constraint_name,
       CASE WHEN COUNT(*) = 0 THEN 'VALID' ELSE 'ORPHANED ROWS' END
FROM information_schema.table_constraints tc
WHERE tc.constraint_type = 'FOREIGN KEY';

-- 4. NULL consistency check
SELECT column_name,
       SUM(CASE WHEN column_value IS NULL THEN 1 ELSE 0 END) AS null_count
FROM information_schema.columns
WHERE table_name = 'users';

-- 5. Sequence sync verification
SELECT sequencename, last_value,
       (SELECT MAX(id) FROM users) AS max_id,
       CASE WHEN last_value >= (SELECT MAX(id) FROM users)
            THEN 'SYNCED' ELSE 'OUT OF SYNC' END AS status
FROM pg_sequences WHERE sequencename LIKE 'users_id%';""", language="sql")


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 5: SUPABASE FEATURES
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "5. Supabase Features":
    st.markdown("""
    <div class="hero-banner">
        <h1>Supabase-Specific Features</h1>
        <p>Row Level Security, Realtime subscriptions, Edge Functions, and PostgREST API</p>
    </div>
    """, unsafe_allow_html=True)

    tabs = st.tabs(["Row Level Security", "Realtime", "PostgREST API", "Edge Functions", "Storage & Auth"])

    with tabs[0]:
        st.subheader("Row Level Security (RLS) Policies")
        st.markdown("Supabase leverages PostgreSQL's native RLS to control data access at the row level.")

        st.code("""-- Enable RLS on all tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see their own profile
CREATE POLICY "Users can view own profile"
  ON users FOR SELECT
  USING (auth.uid() = id::text::uuid);

-- Policy: Users can update their own profile
CREATE POLICY "Users can update own profile"
  ON users FOR UPDATE
  USING (auth.uid() = id::text::uuid)
  WITH CHECK (auth.uid() = id::text::uuid);

-- Policy: Users can only see their own orders
CREATE POLICY "Users can view own orders"
  ON orders FOR SELECT
  USING (auth.uid()::text = user_id::text);

-- Policy: Admins can see all orders
CREATE POLICY "Admins can view all orders"
  ON orders FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM users
      WHERE users.id::text::uuid = auth.uid()
      AND users.role = 'admin'
    )
  );

-- Policy: Order items visible if parent order is visible
CREATE POLICY "Users can view own order items"
  ON order_items FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM orders
      WHERE orders.id = order_items.order_id
      AND orders.user_id::text = auth.uid()::text
    )
  );""", language="sql")

        st.markdown("---")
        st.markdown("**RLS Policy Matrix**")

        rls_data = {
            "Table": ["users", "users", "orders", "orders", "order_items", "products", "audit_log"],
            "Operation": ["SELECT", "UPDATE", "SELECT", "INSERT", "SELECT", "SELECT", "SELECT"],
            "Policy": ["Own profile only", "Own profile only", "Own orders + admin all", "Authenticated users", "Via order ownership", "Public read", "Admin only"],
            "Auth Check": ["auth.uid() = id", "auth.uid() = id", "user_id = auth.uid()", "auth.role() = 'authenticated'", "JOIN orders", "TRUE (public)", "role = 'admin'"],
        }
        st.dataframe(pd.DataFrame(rls_data), use_container_width=True, hide_index=True)

    with tabs[1]:
        st.subheader("Realtime Subscriptions")
        st.markdown("Supabase Realtime enables listening to database changes via WebSocket.")

        st.code("""// JavaScript client — subscribe to order changes
import { createClient } from '@supabase/supabase-js'

const supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY)

// Listen for new orders
const channel = supabase
  .channel('orders-channel')
  .on(
    'postgres_changes',
    {
      event: 'INSERT',
      schema: 'public',
      table: 'orders',
      filter: 'status=eq.pending'
    },
    (payload) => {
      console.log('New order:', payload.new)
      updateOrderDashboard(payload.new)
    }
  )
  .on(
    'postgres_changes',
    {
      event: 'UPDATE',
      schema: 'public',
      table: 'orders',
      filter: 'status=eq.shipped'
    },
    (payload) => {
      console.log('Order shipped:', payload.new)
      sendShipmentNotification(payload.new)
    }
  )
  .subscribe()

// Cleanup
const unsubscribe = () => supabase.removeChannel(channel)""", language="javascript")

        st.markdown("---")
        st.markdown("**Realtime Publication Configuration**")
        st.code("""-- Enable realtime for specific tables
ALTER PUBLICATION supabase_realtime ADD TABLE orders;
ALTER PUBLICATION supabase_realtime ADD TABLE order_items;

-- Verify publication
SELECT * FROM pg_publication_tables
WHERE pubname = 'supabase_realtime';""", language="sql")

    with tabs[2]:
        st.subheader("PostgREST Auto-Generated API")
        st.markdown("Supabase automatically generates REST API endpoints for all tables.")

        endpoints = [
            {"Method": "GET", "Endpoint": "/rest/v1/users?select=id,username,email", "Description": "List users (filtered columns)"},
            {"Method": "GET", "Endpoint": "/rest/v1/orders?user_id=eq.123&order=ordered_at.desc", "Description": "Get user's orders, newest first"},
            {"Method": "GET", "Endpoint": "/rest/v1/orders?select=*,order_items(*,products(name,price))", "Description": "Orders with nested items and products"},
            {"Method": "POST", "Endpoint": "/rest/v1/orders", "Description": "Create new order"},
            {"Method": "PATCH", "Endpoint": "/rest/v1/orders?id=eq.456", "Description": "Update order by ID"},
            {"Method": "DELETE", "Endpoint": "/rest/v1/sessions?expires_at=lt.now()", "Description": "Delete expired sessions"},
            {"Method": "POST", "Endpoint": "/rest/v1/rpc/get_user_order_summary", "Description": "Call stored function"},
        ]
        st.dataframe(pd.DataFrame(endpoints), use_container_width=True, hide_index=True)

        st.markdown("---")
        st.code("""// Supabase JS client examples
// Fetch orders with items (auto-joined via FK)
const { data: orders } = await supabase
  .from('orders')
  .select(`
    id, order_number, status, total_amount,
    order_items (
      quantity, unit_price,
      products ( name, sku )
    )
  `)
  .eq('user_id', userId)
  .order('ordered_at', { ascending: false })
  .limit(20)

// Create order with items (transaction via RPC)
const { data, error } = await supabase.rpc('create_order', {
  p_user_id: userId,
  p_items: [
    { product_id: 1, quantity: 2 },
    { product_id: 5, quantity: 1 }
  ]
})""", language="javascript")

    with tabs[3]:
        st.subheader("Edge Functions (Deno)")
        st.markdown("Serverless functions deployed at the edge for custom business logic.")

        st.code("""// supabase/functions/process-order/index.ts
import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from "https://esm.sh/@supabase/supabase-js@2"

serve(async (req) => {
  const supabase = createClient(
    Deno.env.get('SUPABASE_URL')!,
    Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!
  )

  const { order_id } = await req.json()

  // 1. Get order details
  const { data: order } = await supabase
    .from('orders')
    .select('*, order_items(*, products(*))')
    .eq('id', order_id)
    .single()

  // 2. Validate inventory
  for (const item of order.order_items) {
    const { data: product } = await supabase
      .from('products')
      .select('stock_count')
      .eq('id', item.product_id)
      .single()

    if (product.stock_count < item.quantity) {
      return new Response(
        JSON.stringify({ error: `Insufficient stock: ${item.products.name}` }),
        { status: 400 }
      )
    }
  }

  // 3. Process payment (Stripe)
  const paymentIntent = await stripe.paymentIntents.create({
    amount: Math.round(order.total_amount * 100),
    currency: 'usd',
  })

  // 4. Update order status
  await supabase
    .from('orders')
    .update({ status: 'paid', payment_id: paymentIntent.id })
    .eq('id', order_id)

  // 5. Decrement inventory
  for (const item of order.order_items) {
    await supabase.rpc('decrement_stock', {
      p_product_id: item.product_id,
      p_quantity: item.quantity
    })
  }

  return new Response(
    JSON.stringify({ success: true, payment_id: paymentIntent.id }),
    { headers: { "Content-Type": "application/json" } }
  )
})""", language="typescript")

    with tabs[4]:
        st.subheader("Storage & Auth Integration")

        col_auth, col_storage = st.columns(2)

        with col_auth:
            st.markdown("**Auth Migration**")
            st.markdown("""
            Supabase Auth replaces custom auth tables:
            - Email/password authentication
            - OAuth providers (Google, GitHub, etc.)
            - Magic link (passwordless)
            - Phone/SMS auth
            - JWT tokens with custom claims
            """)
            st.code("""-- Migrate existing users to Supabase Auth
-- Option 1: Bulk import via API
curl -X POST \\
  'https://your-project.supabase.co/auth/v1/admin/users' \\
  -H 'Authorization: Bearer SERVICE_ROLE_KEY' \\
  -H 'Content-Type: application/json' \\
  -d '{
    "email": "user@example.com",
    "password": "temp_password",
    "email_confirm": true,
    "user_metadata": {
      "username": "johndoe",
      "migrated_from": "mysql"
    }
  }'

-- Option 2: Keep existing password hashes
-- (requires bcrypt-compatible hashes)
INSERT INTO auth.users (
  email, encrypted_password,
  email_confirmed_at, raw_user_meta_data
)
SELECT email, password_hash,
  NOW(), jsonb_build_object(
    'username', username,
    'role', role
  )
FROM public.users;""", language="sql")

        with col_storage:
            st.markdown("**Supabase Storage**")
            st.markdown("""
            If MySQL stores file references or BLOBs:
            - Migrate BLOBs to Supabase Storage buckets
            - Update references to storage URLs
            - Apply RLS policies to storage
            """)
            st.code("""// Migrate product images to Supabase Storage
const { data, error } = await supabase.storage
  .from('product-images')
  .upload(
    `products/${product.sku}.jpg`,
    imageBuffer,
    { contentType: 'image/jpeg' }
  )

// Get public URL
const { data: { publicUrl } } = supabase.storage
  .from('product-images')
  .getPublicUrl(`products/${product.sku}.jpg`)

// Update product record
await supabase
  .from('products')
  .update({ image_url: publicUrl })
  .eq('id', product.id)""", language="javascript")


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 6: MIGRATION REPORT
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "6. Migration Report":
    st.markdown("""
    <div class="hero-banner">
        <h1>Migration Report</h1>
        <p>Executive summary, performance benchmarks, and post-migration recommendations</p>
    </div>
    """, unsafe_allow_html=True)

    timeline_df = generate_migration_timeline()
    val_df = generate_validation_results()

    # Executive Summary
    st.subheader("Executive Summary")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Tables Migrated", "7/7")
    c2.metric("Total Rows", f"{sum(timeline_df['rows']):,}")
    c3.metric("Data Volume", f"{sum(timeline_df['size_mb']):,.1f} MB")
    c4.metric("Migration Time", f"{timeline_df['end_min'].max()} min")
    c5.metric("Validation", "ALL PASS")

    st.markdown("---")

    # Before/After comparison
    st.subheader("Before & After Comparison")

    col_before, col_after = st.columns(2)

    with col_before:
        st.markdown("""
        <div style="background: #2D2D2D; border: 2px solid #FF9800; border-radius: 12px; padding: 1.5rem;">
            <h3 style="color: #FF9800; margin-top: 0;">MySQL 8.0 (Before)</h3>
            <ul>
                <li><strong>Engine:</strong> InnoDB</li>
                <li><strong>Auth:</strong> Custom users table + bcrypt</li>
                <li><strong>API:</strong> Custom REST API (Express/Django)</li>
                <li><strong>Realtime:</strong> Polling or custom WebSocket</li>
                <li><strong>File Storage:</strong> Local disk / S3</li>
                <li><strong>Security:</strong> Application-level auth checks</li>
                <li><strong>Hosting:</strong> Self-managed VPS / RDS</li>
                <li><strong>Full-text Search:</strong> FULLTEXT indexes</li>
                <li><strong>JSON:</strong> JSON type (text-based)</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with col_after:
        st.markdown("""
        <div style="background: #2D2D2D; border: 2px solid #3ECF8E; border-radius: 12px; padding: 1.5rem;">
            <h3 style="color: #3ECF8E; margin-top: 0;">Supabase / PostgreSQL 15 (After)</h3>
            <ul>
                <li><strong>Engine:</strong> PostgreSQL with extensions</li>
                <li><strong>Auth:</strong> Supabase Auth (JWT, OAuth, MFA)</li>
                <li><strong>API:</strong> Auto-generated PostgREST API</li>
                <li><strong>Realtime:</strong> Native WebSocket subscriptions</li>
                <li><strong>File Storage:</strong> Supabase Storage (S3-compatible)</li>
                <li><strong>Security:</strong> Row Level Security (RLS)</li>
                <li><strong>Hosting:</strong> Managed Supabase cloud</li>
                <li><strong>Full-text Search:</strong> tsvector + pg_trgm</li>
                <li><strong>JSON:</strong> JSONB (binary, indexable)</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # Performance benchmarks
    st.subheader("Performance Benchmarks")

    benchmark_data = pd.DataFrame({
        "Query": [
            "Simple SELECT by PK",
            "JOIN 3 tables",
            "Full-text search",
            "JSON field query",
            "Aggregation (GROUP BY)",
            "Bulk INSERT (10k rows)",
            "Complex subquery",
        ],
        "MySQL (ms)": [2.1, 45.3, 28.7, 15.2, 89.4, 1240, 156.8],
        "PostgreSQL (ms)": [1.8, 32.1, 12.4, 8.6, 52.7, 980, 98.3],
    })
    benchmark_data["Improvement"] = ((benchmark_data["MySQL (ms)"] - benchmark_data["PostgreSQL (ms)"]) / benchmark_data["MySQL (ms)"] * 100).round(1)

    fig_bench = go.Figure()
    fig_bench.add_trace(go.Bar(
        name="MySQL", x=benchmark_data["Query"], y=benchmark_data["MySQL (ms)"],
        marker_color="#FF9800",
    ))
    fig_bench.add_trace(go.Bar(
        name="PostgreSQL", x=benchmark_data["Query"], y=benchmark_data["PostgreSQL (ms)"],
        marker_color="#3ECF8E",
    ))
    fig_bench.update_layout(
        barmode="group", height=400,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#EDEDED"),
        xaxis=dict(gridcolor="#333", tickangle=-30),
        yaxis=dict(gridcolor="#333", title="Latency (ms)"),
        legend=dict(orientation="h", y=1.1),
    )
    st.plotly_chart(fig_bench, use_container_width=True)

    st.dataframe(benchmark_data, use_container_width=True, hide_index=True)

    st.markdown("---")

    # Post-migration checklist
    st.subheader("Post-Migration Checklist")

    checklist = [
        ("Schema Validation", "All tables, columns, and types verified", True),
        ("Row Count Match", "All 12M+ rows match between source and target", True),
        ("Checksum Verification", "MD5 checksums match for all tables", True),
        ("Foreign Key Constraints", "All FK relationships preserved and valid", True),
        ("Index Recreation", "All indexes recreated (FULLTEXT → GIN/tsvector)", True),
        ("Sequence Sync", "All auto-increment sequences synced to max values", True),
        ("RLS Policies", "Row Level Security policies applied to all tables", True),
        ("Realtime Setup", "Realtime publication configured for orders/items", True),
        ("Auth Migration", "User credentials migrated to Supabase Auth", True),
        ("API Testing", "PostgREST endpoints tested for all CRUD operations", True),
        ("Performance Testing", "Query benchmarks show improved performance", True),
        ("Rollback Plan", "MySQL source preserved for 30-day rollback window", True),
    ]

    for item, desc, done in checklist:
        icon = "+" if done else "-"
        st.markdown(f"- [x] **{item}** — {desc}")

    st.markdown("---")

    # Recommendations
    st.subheader("Recommendations")
    st.markdown("""
    1. **Enable connection pooling** — Use Supabase's built-in PgBouncer for production workloads
    2. **Set up monitoring** — Configure alerts for slow queries, connection limits, and storage usage
    3. **Implement backups** — Enable Point-in-Time Recovery (PITR) for production databases
    4. **Optimize JSONB queries** — Add GIN indexes on frequently queried JSONB fields
    5. **Review RLS policies** — Load test with concurrent users to verify policy performance
    6. **Sunset MySQL** — Keep MySQL running for 30 days as rollback, then decommission
    7. **Update application code** — Replace MySQL client with Supabase JS/Python client
    8. **CI/CD integration** — Add database migration scripts to deployment pipeline
    """)

    # Cost comparison
    st.markdown("---")
    st.subheader("Estimated Monthly Cost Comparison")

    cost_data = pd.DataFrame({
        "Component": ["Database Hosting", "API Server", "Auth Service", "File Storage", "Realtime", "Monitoring", "Total"],
        "MySQL + Custom Stack": ["$85 (RDS)", "$40 (EC2)", "$15 (Auth0/custom)", "$10 (S3)", "$20 (custom WS)", "$15 (Datadog)", "$185"],
        "Supabase Pro": ["$25 (included)", "$0 (PostgREST)", "$0 (built-in)", "$0 (100GB)", "$0 (built-in)", "$0 (dashboard)", "$25"],
    })
    st.dataframe(cost_data, use_container_width=True, hide_index=True)

    st.info("Estimated 86% cost reduction by consolidating on Supabase Pro plan ($25/mo) vs self-managed MySQL stack ($185/mo).")
