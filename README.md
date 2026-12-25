# Grubhub Data Pipeline

A food delivery company collects addresses and payment history every day. This
project reuses that data in two ways:

1. **Warehouse zones:** find where a 10-15 minute grocery delivery company should
   place its warehouses, using food order addresses.
2. **Payment rewards:** group customers by card, UPI or cash, and send each group a
   suitable offer.

This is a portfolio project. It is not affiliated with Grubhub.

**Status:** the project setup is complete. The pipeline below is planned, not built.

## What is real and what is synthetic

| Real (planned sources) | Synthetic |
|---|---|
| Restaurant locations, population, map boundaries | Customers, addresses, riders, menus, orders, payments, reviews |

The orders are simulated, so results will show that the method works. They will not
prove real demand in Chennai.

## Planned architecture

```text
REAL: OSM restaurants --+
                        +--> Supabase Postgres (OLTP, the app database)
SYNTHETIC: customers, --+         |
addresses, riders, orders,        | full load first, then incremental
payments, reviews                 v
REAL: population, --------> R2 BRONZE (raw Parquet files + load log)
map boundaries                    |
                                  v
                     DuckDB + dbt: SILVER --> GOLD (OLAP)
                                  |
             +--------------------+--------------------+
             v                    v                    v
      warehouse zones      payment groups       business metrics
             |                    |                    |
             +---------> read-only FastAPI <-----------+
                                  |
                           React website

AI: reads Silver reviews, writes results back for Gold, answers via FastAPI
Dagster: runs and tracks every data step
n8n + Resend: triggers, alert emails, a few test offer emails
```

## Setup

You need [Git](https://git-scm.com/) and [uv](https://docs.astral.sh/uv/). `uv sync`
creates a separate virtual environment in `.venv` with Python 3.13.

```powershell
uv sync
uv run pytest
```

The tests need no accounts or passwords. Before running later stages, copy
`.env.example` to `.env` and fill in your values. Never commit `.env`.

## Checkpoints

- [x] 0. Architecture
- [x] 1. Project setup
- [ ] 2. App database design and data generator
- [ ] 3. Extraction and Bronze
- [ ] 4. Silver
- [ ] 5. Gold
- [ ] 6. Orchestration
- [ ] 7. Website
- [ ] 8. Warehouse zones
- [ ] 9. AI layer
- [ ] 10. Final checks and demo

## Verified claims

Only results we have really run:

- 2026-12-25: 16 of 16 setup tests pass on Python 3.13.

## Documents

- [Design](docs/superpowers/specs/2026-12-25-grubhub-data-pipeline-design.md)
- [Decisions log](docs/decisions.md)

## Data credits

Planned data sources:

- Restaurants: © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright)
- Population: [WorldPop](https://www.worldpop.org/), CC BY 4.0
