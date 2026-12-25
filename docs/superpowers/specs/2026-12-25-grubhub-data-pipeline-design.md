# Grubhub data pipeline: design

Status: **waiting for Vidhursh's approval**. No code exists yet.

Labels used here:
- **Decided**: Vidhursh chose it.
- **Proposed**: Claude's suggestion, open to change.

## 1. The idea

A food delivery company (the parent) earns money by connecting customers,
restaurants and riders. Over time it collects a lot of data. That data should
not be wasted. This project reuses it in two ways:

1. **Warehouse placement.** Group the delivery addresses of food orders, find
   where demand is highest, and recommend where a 10-15 minute grocery delivery
   company (the child) should place its warehouses.
2. **Payment rewards.** Use payment history to see who pays by card, UPI or
   cash, then send each group a suitable partner-card or online-payment offer.

No grocery data is needed. The output is a warehouse location, not a grocery
sales forecast.

It is a portfolio project. Success means Vidhursh can demo it in a 1-minute
video and defend every decision in an interview.

## 2. Goals and limits

**Goals**
- Working path from app database to website, with full and incremental loads
- Ranked warehouse zones in Chennai, each with a reason
- Payment groups that lead to a recorded notification
- AI layer over reviews: sentiment/topic, chat with sources, safe text-to-SQL
- Every number we publish comes from a run we really did

**Not included**
- Grocery products, stock or grocery orders
- Real customers, real payments or real card numbers
- Public hosting (the demo is a video)
- S3, Snowflake, Airflow, Streamlit, Mailchimp

**This would be a failure even if it runs**
- Claiming that simulated orders prove real demand in Chennai
- Tables or columns that Vidhursh did not choose
- Duplicate rows, repeated notifications or repeated paid AI calls after a rerun

## 3. Architecture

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

| Part | Job | Status |
|---|---|---|
| Supabase Postgres | App database (OLTP) | Decided |
| Cloudflare R2 | Cloud file storage: raw data and a copy of Gold | Proposed |
| DuckDB | Analytics database (OLAP), a local file | Proposed |
| dbt | Cleans data and builds Gold | Decided |
| Dagster | Runs data steps, retries, backfills | Decided |
| n8n + Resend | Triggers and emails only | Decided |
| FastAPI | The only route from data to website | Decided |
| React + Vite, React Flow, MapLibre | Website, lineage view, map | Decided |

**Backup rule.** Git stores the code. R2 stores the data. The DuckDB file is not
put in Git, because it is large and can be rebuilt from Bronze. AI results are
also saved to R2, because rebuilding them would cost money.

**Load log.** Each load records the file, row count, time and status.

## 4. Approaches considered

| Approach | Trade-off | Result |
|---|---|---|
| All data synthetic | Simplest, but the map has no real base | Rejected |
| **Real map, synthetic activity** | Full pipeline with a real base; orders are still simulated | **Chosen** |
| Public data only | Most honest, but has no orders to load | Rejected |

## 5. Data

**Real**
- Restaurants: OpenStreetMap. 1,341 restaurants, cafes and fast-food places were
  counted in a box around Chennai; 517 have a cuisine tag. Licence is ODbL:
  credit is required and share-alike rules apply.
- Population: WorldPop, 100 m squares, CC BY 4.0. These are modelled estimates.
- Boundaries: OpenCity 2022 ward map, listed as public domain. The file format is
  not checked yet. If it does not work, use an equal-size grid.
- Area names such as Anna Nagar or Padi are localities, not wards. A source for
  locality names must be checked before the map stage.

**Synthetic**
- Customers, addresses, riders, menus, orders, payments and reviews

**Starting table list.** Only `payments` is approved as a table. The rest is
proposed, and Vidhursh makes the final choice of tables and columns at
Checkpoint 2.

| OLTP table | One row is | Likely OLAP role |
|---|---|---|
| customers | one person | dimension |
| customer_addresses | one saved location | dimension |
| restaurants | one outlet | dimension |
| menu_items | one dish at one restaurant | dimension |
| riders | one delivery person | dimension |
| orders | one order | fact |
| order_items | one dish line in an order | fact |
| payments | one payment attempt | fact |
| reviews | one review of an order | fact |

`payments` covers card, UPI and cash, including failed attempts and refunds.
Card numbers are never stored, not even fake ones.

## 6. Warehouse zones

**Decided:** food order addresses are the main signal. This replaces the earlier
idea of scoring only on population and grocery shops.

**Proposed method**
1. Place each order on the map using its delivery address.
2. Group orders into zones. Count orders and different customers, so one heavy
   user cannot make a zone look popular.
3. For each possible warehouse spot, count the orders it could reach in 10-15
   minutes.
4. Pick the best spot. Remove the orders it already covers, then pick the next.
   This stops five warehouses landing in one busy cluster.
5. Show the top zones with order count, customer count, coverage and a reason.

**How we avoid a circular result**
- Do not hard-code Anna Nagar, Padi, Purasaiwakkam, Koyambedu or Choolaimedu as
  winners. The generator places demand using real population and real restaurant
  density, plus random variation.
- Those five areas are Vidhursh's prediction. We compare the result with it.
- Compare the zones with a simple population-only ranking, to show what order
  data adds.

**Honest claim:** "I built and tested a warehouse placement method on simulated
orders over a real map." Not: "Anna Nagar is the best place for a warehouse."
Food demand is also only a proxy for grocery demand.

**Privacy.** Customers gave their address for food delivery, not for a second
company. The child company therefore receives zone totals only, never names or
exact addresses.

## 7. Payment rewards

| Group (proposed rule: most-used method) | Message |
|---|---|
| Efficient card payer: mostly card | Keep using your partner card for more rewards |
| Payable entity: mostly UPI | Try our partner card and earn rewards |
| Cash payable entity: mostly cash | Pay online next time and save |

- The partner card is invented. No real bank is named.
- Offers appear in a notification feed on the website.
- Only a few test emails are sent, all to Vidhursh.
- Every offer is recorded, so a rerun never sends it twice.
- Customers with too few orders are not grouped. The minimum is set later.

## 8. Limits to respect

- **Supabase free plan:** 500 MB database, 5 GB egress. Projects may pause after a
  quiet week. Start with 100K orders and measure. Larger tests go in batches with
  old orders archived.
- **Archiving is not deleting.** Removing an old order from Supabase must not
  remove it from Gold.
- **R2 free plan:** 10 GB storage a month. Going over is billed.
- **Resend free plan:** 100 emails a day, 3,000 a month.
- **Laptop:** about 12 GB free disk when checked on 2026-12-23.
- **Python:** 3.12 is proposed. The laptop has 3.13, where support in these tools
  is less certain.
- **Git:** the user folder is itself a Git repo. This project needs its own repo
  before any commit.
- **Alerts:** if everything runs on the laptop and it is off, no alert is sent.

## 9. Naming

- Parent company: **Grubhub** (decided). README states the project is not
  affiliated with Grubhub, and their logo is not used.
- Child company: described as the "Blinkit idea". An invented name is proposed for
  the website.

## 10. Decided later, with Vidhursh

| Checkpoint | Decision |
|---|---|
| 2 | Final OLTP tables and columns; whether an order can change rider; where sent offers are recorded |
| 5 | Gold facts, dimensions and history |
| 8 | Zone size, travel distance for 10-15 minutes, number of warehouses, score weights |
| 9 | AI provider and spending cap |

Claude may choose code structure, library versions and test layout, and must
report those choices at each checkpoint.
