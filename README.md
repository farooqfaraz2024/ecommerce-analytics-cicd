# E-commerce Analytics with CI/CD

![CI](https://github.com/farooqfaraz2024/ecommerce-analytics-cicd/actions/workflows/ci.yml/badge.svg)
![CD](https://github.com/farooqfaraz2024/ecommerce-analytics-cicd/actions/workflows/cd.yml/badge.svg)

A small but complete **analytics engineering** project that treats tracking, SQL and data marts like software. Every change goes through a **CI/CD (Continuous Integration / Continuous Deployment) pipeline** on GitHub Actions:

- **CI** checks every pull request: tracking plan validation, SQL linting, and a full dbt build with 28 data tests. Broken data can't be merged.
- **CD** deploys on every merge to `main`: rebuilds and tests the production marts, then publishes the data documentation and the mart CSVs to GitHub Pages.

The data is synthetic event data from a fictional online fruit shop ("AmpliFruit"). No real customer data is used.

**Live documentation:** https://farooqfaraz2024.github.io/ecommerce-analytics-cicd/

---

## Pipeline

```mermaid
flowchart LR
    A[Change SQL / tracking plan<br>on a branch] --> B[Open pull request]
    B --> C{CI: data quality checks}
    C -->|1. Tracking plan check| C
    C -->|2. SQL lint| C
    C -->|3. dbt build + 28 tests| C
    C -- fail --> X[Merge blocked]
    C -- pass --> D[Review and merge to main]
    D --> E[CD: build and test prod marts]
    E --> F[Publish dbt docs + mart CSVs<br>to GitHub Pages]
```

| Stage | Workflow | Trigger | What it does |
|---|---|---|---|
| **CI** | `.github/workflows/ci.yml` | Pull request to `main` | Validates raw events against the tracking plan, lints SQL with SQLFluff, builds all models in a throw-away DuckDB database and runs every data test. Writes a results table to the run summary. |
| **CD** | `.github/workflows/cd.yml` | Merge to `main` | Rebuilds and tests the production marts, generates dbt documentation with lineage, exports the marts to CSV, and deploys everything to GitHub Pages. |

## Data model

```mermaid
flowchart LR
    raw_events[(raw_events<br>seed)] --> stg_events
    raw_products[(raw_products<br>seed)] --> stg_products
    stg_events --> fct_orders
    stg_events --> fct_order_lines
    stg_products --> fct_order_lines
    stg_events --> fct_daily_funnel
    stg_events --> dim_customers
    fct_orders --> dim_customers
```

| Mart | Grain | Answers |
|---|---|---|
| `fct_orders` | One row per order | Orders, revenue and AOV (average order value) by day, city, platform |
| `fct_order_lines` | One row per product in an order | Best-selling products and categories, e.g. by city |
| `dim_customers` | One row per user | Lifetime revenue, order count, repeat customers |
| `fct_daily_funnel` | One row per day | Visit → view → add to cart → checkout → purchase, with conversion rates |

## Quality checks

| Check | Tool | Example of what it catches |
|---|---|---|
| Event names in the data match the tracking plan | `scripts/validate_tracking_plan.py` | A developer sends `add_to_cart` instead of `Product Added` |
| Naming conventions | same script | Event not in Title Case, property not in snake_case |
| Required properties are filled in | same script | `Order Completed` without `order_id` |
| SQL style and syntax | SQLFluff | Inconsistent keywords, unreadable SQL |
| Primary keys unique and not null | dbt generic tests | Duplicated orders inflating revenue |
| Valid values and relationships | dbt generic tests | Unknown platform, product missing from the catalogue |
| Business rules | dbt singular tests (`tests/`) | Negative revenue, revenue ≠ quantity × price, orders without a checkout event |

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DBT_PROFILES_DIR=.                              # Windows: set DBT_PROFILES_DIR=.

python scripts/validate_tracking_plan.py   # tracking plan check
sqlfluff lint models tests macros           # SQL lint
dbt build                                   # build models + run tests (dev.duckdb)
dbt docs generate && dbt docs serve         # browse docs and lineage
```

To regenerate the synthetic data: `python scripts/generate_events.py --users 1000 --days 120`.

## Set up on GitHub (one time)

1. Push the repository to GitHub.
2. **Settings → Pages → Build and deployment → Source: GitHub Actions** (lets CD publish the docs).
3. **Settings → Branches → Add branch protection rule** for `main`: tick *Require a pull request before merging* and *Require status checks to pass*, then select **quality-checks**. Now nothing reaches `main` without passing CI.
4. Replace the GitHub username in this README with your own if you fork the project.

## Try it: watch CI block a bad change

1. Create a branch, open `seeds/raw_events.csv` and rename one `Product Added` to `add_to_cart`.
2. Commit, push and open a pull request.
3. CI fails at step 1 (*event not in the tracking plan*), and the dbt `accepted_values` test fails too. The pull request can't be merged.
4. Revert the change: CI turns green and the merge button unlocks.

## Project structure

```
.github/workflows/   ci.yml (pull request checks), cd.yml (deploy)
tracking_plan/       tracking_plan.yml – events, properties, owners, required fields
seeds/               synthetic raw events and product catalogue (CSV)
models/staging/      cleaned views over the raw data
models/marts/        fact and dimension tables + tests and docs (_marts.yml)
tests/               business-rule tests in SQL
scripts/             data generator, tracking plan validator, run summary, mart export
profiles.yml         dev / ci / prod targets (DuckDB)
```

## Tech stack

dbt Core · DuckDB · SQL · Python · SQLFluff · GitHub Actions · GitHub Pages · YAML

## Running on BigQuery

The models use standard SQL. To run them on Google BigQuery instead of DuckDB, install `dbt-bigquery`, uncomment the `bigquery` target in `profiles.yml`, store a service-account key as the GitHub secret `GCP_SA_KEY`, and authenticate in the workflow with `google-github-actions/auth`. DuckDB is used by default so the pipeline runs for free, with no cloud account or secrets.
