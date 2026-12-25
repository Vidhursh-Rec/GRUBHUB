# Decisions log

Every design decision, with its reason. "Vidhursh" means Vidhursh made the
choice. "Approved" means Claude proposed it and Vidhursh approved it.

| Date | Decision | Reason | Who |
|---|---|---|---|
| 2026-12-23 | Real Chennai map with synthetic customers and orders | Real customer data is private, and an all-synthetic map has no real base | Vidhursh, from three options |
| 2026-12-25 | Two databases: OLTP for the app, OLAP for analytics | The app does many small writes; analytics does large scans | Vidhursh |
| 2026-12-25 | Parent company is called Grubhub, with a non-affiliation notice | Grubhub does not operate in India; the notice avoids confusion with the real brand | Vidhursh; notice approved |
| 2026-12-25 | Demo by a 1-minute video, no public hosting | Shows the full pipeline without hosting cost | Vidhursh |
| 2026-12-25 | FastAPI is the only route from data to the website | Keeps keys out of the browser and leaves one place to control access | Vidhursh, confirming Claude's proposal |
| 2026-12-25 | `payments` is its own table, one row per attempt | Keeps failed attempts, retries and refunds, which a column on orders would lose | Approved |
| 2026-12-25 | Use payment history to send card and online-payment offers | Turns stored payment data into an action | Vidhursh |
| 2026-12-25 | Food order addresses choose the warehouse zones | The parent company's address data should help the child company, not be wasted | Vidhursh |
| 2026-12-25 | The child company receives zone totals only | Customers shared addresses for food delivery, not for a second company | Approved |
| 2026-12-25 | R2 stores raw files and a copy of Gold | Everything can be rebuilt if the laptop file is lost | Approved |
| 2026-12-25 | The DuckDB file is not stored in Git | It is large and can be rebuilt; Git stores the code that rebuilds it | Approved |
| 2026-12-23 | Dagster runs data steps; n8n and Resend only send triggers and alerts | Dagster understands tables, dependencies and backfills | Vidhursh, in the project prompt |
| 2026-12-25 | Python 3.13 in a project virtual environment | Keeps packages separate from other projects; planned packages resolve on 3.13 | Environment: Vidhursh; version approved |
| 2026-12-25 | Course material is not published | The repo is public and the slides belong to someone else | Approved |

Tables and columns are decided at Checkpoint 2. Only `payments` is approved so far.
