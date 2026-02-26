# MySQL to PostgreSQL/Supabase Migration Tool Demo

An interactive Streamlit application demonstrating a complete **MySQL to PostgreSQL/Supabase database migration** — with source analysis, automatic schema mapping, live migration simulation, data validation, and Supabase-specific feature configuration.

**[View Live Demo](https://anualli-demo-mysql-postgresql-migration-app-rtfnbe.streamlit.app)**

---

## What This Project Demonstrates

This demo simulates a real-world database migration for an e-commerce platform (7 tables, 12M+ rows), showcasing:

- **Source Database Analysis** with table size treemaps, entity relationship diagrams, column-level schema exploration, and migration complexity scoring
- **Automatic Schema Mapping** covering 21 MySQL → PostgreSQL type conversions (ENUM → custom types, TINYINT(1) → BOOLEAN, JSON → JSONB, etc.) with side-by-side DDL comparison and auto-generated migration scripts
- **Live Migration Simulator** with animated progress tracking, Gantt timeline, throughput charts, and pgloader configuration
- **Post-Migration Validation** including row count matching, checksum verification, foreign key constraint checks, and index recreation validation
- **Supabase Features** — Row Level Security (RLS) policies, Realtime subscriptions, PostgREST auto-generated API, Edge Functions, and Storage/Auth migration patterns
- **Migration Report** with before/after comparison, performance benchmarks (MySQL vs PostgreSQL), post-migration checklist, and cost analysis showing 86% savings

The app models a complete e-commerce database (users, products, orders, order_items, categories, sessions, audit_log) with realistic data volumes and relationships.

---

## Screenshots

### Source DB Analysis
Table size treemap, entity relationship diagram, column explorer, and migration complexity assessment.

![Source DB Analysis](screenshots/page1_source_db_analysis.png)

### Schema Mapping
21 type conversion rules, side-by-side MySQL vs PostgreSQL DDL, and auto-generated migration scripts.

![Schema Mapping](screenshots/page2_schema_mapping.png)

### Migration Simulator
Animated migration progress with Gantt timeline, throughput metrics, and pgloader configuration.

![Migration Simulator](screenshots/page3_migration_simulator.png)

### Data Validation
Row count comparison, checksum verification, FK constraint checks, and validation SQL queries.

![Data Validation](screenshots/page4_data_validation.png)

### Supabase Features
RLS policies, Realtime subscriptions, PostgREST API endpoints, Edge Functions, and Auth migration.

![Supabase Features](screenshots/page5_supabase_features.png)

### Migration Report
Before/after comparison, performance benchmarks, post-migration checklist, and cost analysis.

![Migration Report](screenshots/page6_migration_report.png)

---

## Tech Stack

- **Source:** MySQL 8.0 (InnoDB)
- **Target:** PostgreSQL 15 / Supabase
- **Migration:** pgloader, custom migration scripts
- **Supabase:** RLS, Realtime, PostgREST, Edge Functions (Deno)
- **Visualization:** Streamlit, Plotly
- **Languages:** Python, SQL, JavaScript/TypeScript

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## License

MIT
