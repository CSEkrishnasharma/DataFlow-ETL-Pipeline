# Snowflake Stock Market ETL Pipeline

An end-to-end data engineering pipeline that extracts daily stock market data from a public API, lands it in Snowflake, transforms it with dbt, orchestrates the whole flow with Airflow, and validates every change via CI on GitHub Actions.

Built to demonstrate production-style data engineering practices — not a toy tutorial: incremental extraction, layered SQL modeling, automated testing, and a scheduled DAG rather than a manual script.

## Architecture

```
                 ┌──────────────────┐
                 │  Alpha Vantage    │
                 │  Stock API        │
                 └────────┬──────────┘
                          │  (Python extractor, incremental)
                          ▼
                 ┌──────────────────┐
                 │  Raw landing      │  local/S3 stage (Parquet/JSON)
                 └────────┬──────────┘
                          │  COPY INTO
                          ▼
                 ┌──────────────────┐
                 │ Snowflake RAW     │  VARIANT columns, semi-structured
                 └────────┬──────────┘
                          │  dbt (staging)
                          ▼
                 ┌──────────────────┐
                 │ Snowflake STAGING │  flattened, typed, deduped
                 └────────┬──────────┘
                          │  dbt (intermediate)
                          ▼
                 ┌──────────────────┐
                 │ INTERMEDIATE      │  daily returns, joins
                 └────────┬──────────┘
                          │  dbt (marts)
                          ▼
                 ┌──────────────────┐
                 │ MARTS             │  fct_stock_prices, moving averages
                 └────────┬──────────┘
                          │
                          ▼
                 ┌──────────────────┐
                 │ Streamlit         │  dashboard / BI layer
                 └──────────────────┘

Orchestration: Airflow DAG runs extractor → COPY INTO → dbt run → dbt test daily
CI: GitHub Actions runs dbt tests + SQL lint on every pull request
```

## Why this project

This repo is meant to demonstrate:

- **Incremental, idempotent extraction** — watermark-based pulls, not full reloads every run
- **Proper Snowflake modeling** — RAW → STAGING → INTERMEDIATE → MARTS schema separation
- **Semi-structured data handling** — raw API JSON loaded into `VARIANT`, flattened in staging
- **dbt best practices** — sources, staging models, tests (schema + custom SQL), documentation
- **Real orchestration** — an Airflow DAG with retries and task dependencies, not a cron job calling a script
- **CI/CD** — automated dbt tests on every PR via GitHub Actions
- **Cost awareness** — warehouse auto-suspend/auto-resume, sized appropriately
- **Secrets hygiene** — all credentials via environment variables / GitHub Secrets, never committed

## Repo structure

```
snowflake-etl-pipeline/
├── extractor/              # Python: pulls data from Alpha Vantage, writes to raw stage
│   ├── api_client.py
│   ├── extract.py
│   └── config.py
├── snowflake_setup/        # DDL: databases, warehouses, raw tables, COPY INTO
│   ├── 01_setup_database.sql
│   ├── 02_setup_tables.sql
│   └── 03_copy_into.sql
├── dbt_project/            # dbt models: staging → intermediate → marts
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   └── tests/
├── orchestration/
│   └── dags/stock_pipeline_dag.py   # Airflow DAG
├── dashboard/
│   └── app.py               # Streamlit dashboard on top of the marts
├── .github/workflows/ci.yml # dbt test + lint on every PR
└── requirements.txt
```

## Setup

### 1. Snowflake

1. Create a [free trial account](https://signup.snowflake.com/).
2. Run the scripts in `snowflake_setup/` in order, in a Snowflake worksheet, to create the database, warehouse (auto-suspend enabled), schemas, and raw tables.

### 2. API key

1. Get a free key from [Alpha Vantage](https://www.alphavantage.co/support/#api-key).
2. Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

### 3. Python environment

```bash
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Run the extractor manually (first load)

```bash
python extractor/extract.py --symbol AAPL --full-refresh
```

Subsequent runs pull only new data since the last watermark:

```bash
python extractor/extract.py --symbol AAPL
```

### 5. Load into Snowflake

```bash
snowsql -f snowflake_setup/03_copy_into.sql
```

(Or automate this step — see the Airflow DAG below.)

### 6. Run dbt

```bash
cd dbt_project
dbt deps
dbt run
dbt test
dbt docs generate && dbt docs serve
```

### 7. Orchestrate with Airflow

Copy `orchestration/dags/stock_pipeline_dag.py` into your Airflow `dags/` folder. It runs: extract → COPY INTO → dbt run → dbt test, daily after market close, with retries on failure.

### 8. Dashboard (optional)

```bash
streamlit run dashboard/app.py
```

## CI/CD

`.github/workflows/ci.yml` runs on every pull request:
- Installs dbt and dependencies
- Runs `dbt compile` to catch SQL errors
- Runs `dbt test` against a CI/dev Snowflake schema
- Fails the PR if any test fails

Add these secrets to your GitHub repo (Settings → Secrets → Actions):
`SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`, `SNOWFLAKE_ROLE`, `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_DATABASE`

## Data model

| Layer | Schema | Purpose |
|---|---|---|
| Raw | `RAW` | Untouched API responses as `VARIANT` |
| Staging | `STAGING` | Flattened, typed, one row per symbol/date |
| Intermediate | `INTERMEDIATE` | Daily returns, gap-fill, joins |
| Marts | `MARTS` | `fct_stock_prices`, `fct_moving_averages` — analytics-ready |

## Tech stack

- **Snowflake** — cloud data warehouse
- **Python** — extraction (`requests`, `pandas`)
- **dbt** — transformation, testing, documentation
- **Airflow** — orchestration
- **GitHub Actions** — CI
- **Streamlit** — lightweight BI layer

## License

MIT — see `LICENSE`.
