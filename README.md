# Eat Good: Sales Pipeline in Microsoft Fabric

An end-to-end data pipeline for **Eat Good**, a cloud kitchen company with **75 kitchens** in Mumbai, Bengaluru, Hyderabad and Chennai.
Raw SQLite order data goes through a **bronze → silver → gold** medallion architecture in Microsoft Fabric. The result is a Direct Lake semantic model and a Power BI report that Finance can trust.

**Stack:** Microsoft Fabric · OneLake · Lakehouse (Delta) · PySpark notebooks · Data Pipelines · Direct Lake · DAX · Power BI · Fabric CLI

---

## The business problem

Finance wants one number they can trust: **food sales from delivered orders**, by city, kitchen, channel, item and month.

The raw data makes that hard:

| Problem in the data | How it's handled |
|---|---|
| The app re-sends an order every time it changes, so one order appears many times | Keep only the copy with the newest `loaded_at` |
| Exact duplicates when the network drops | Removed during dedup |
| Orders arrive 1–2 days late | Incremental load on `_loaded_at`, not on order date |
| A 1 AM order belongs to the previous day (kitchens close at 2 AM) | Report on **business date**, never the order timestamp |
| Money is stored in paise and mixed with fees, tips and discounts | Revenue = line amounts of delivered orders ÷ 100, before discount |
| Cancelled orders | Excluded from revenue |
| Junk lines (no amount, quantity ≤ 0) | **Not deleted.** Moved to `silver_rejects` with a reason, so Finance can audit them |
| City typed by hand ("Bombay", "BLR") | Mapped to the 4 official cities; an unknown spelling fails the check |
| Items removed from the menu | Kept as "Unknown item", so no revenue is lost |

The full rules are in [domain_context.md](domain_context.md), and every table and column is described in [data_dictionary.md](data_dictionary.md).

---

## Architecture

```
SQLite (.db)  ──fab cp──▶  lh_bronze/Files/source
                                 │
                    nb_01_bronze │  raw copy as Delta tables (bronze_<table>)
                                 ▼
                    nb_02_silver │  dedup, clean, business rules → silver_<table> + silver_rejects
                                 ▼
                    nb_03_gold   │  star schema → fact_sales + dim_date / dim_kitchen / dim_channel / dim_menu_item
                                 ▼
               sm_eatgood_sales (Direct Lake)  ──▶  rpt_eatgood_sales (Power BI)

            pl_daily runs nb_01 → nb_02 → nb_03, each step only if the previous one succeeded
```

### Data model

![ERD](eatgood_erd.png)

---

## Key design decisions

- **Incremental loads.** Small tables are fully replaced on each run. `orders` and `order_lines` load only rows newer than the latest `_loaded_at` already in the table.
- **Late data in gold.** `fact_sales` rewrites only the **business dates** whose silver data changed, so late orders land in the correct day without a full reload.
- **One shared Spark session.** All notebooks run in `pl_daily` with the session tag `eatgood_daily` and *high concurrency for pipelines* turned on. Starting the notebooks as separate jobs caused HTTP 430 (capacity throttling) errors.
- **Self-checking notebooks.** Every notebook ends with a check that prints `PASS` or `FAIL`. For example, it checks that lines kept plus lines rejected equal the bronze lines, and that every kept line has a menu item.
- **Config in one place.** `nb_00_config` holds every name and path. The other notebooks start with `%run nb_00_config`.
- **Model and report as code.** `tools/make_sm.py` and `tools/make_rpt.py` generate the semantic model (TMDL) and the report (PBIR), so every change is reviewable in Git.

---

## Semantic model highlights (DAX)

- `Revenue`, `Delivered orders`, `Avg order value`, `Items per order`
- `% vs PM` for each of the above, **anchored on the last sale date** rather than today. A finished month is compared with the whole previous month. The latest month is compared like-for-like, from day 1 to the same day of the previous month.
- KPI card labels with ▲/▼ arrows and green or red conditional colours
- Revenue in Indian units (₹ lakh / ₹ crore) and a 7-day rolling average
- `dim_date[month_label]` names the newest month "Latest month", so the Month slicer always opens on the current data

### Report

![Report mockup](report_mockup.png)

---

## Repository layout

| Path | What's in it |
|---|---|
| `notebooks/` | `nb_00_config`, `nb_01_bronze`, `nb_02_silver`, `nb_03_gold` (Fabric Git format) |
| `pipelines/pl_daily.DataPipeline/` | The daily orchestration pipeline |
| `tools/make_sm.py`, `tools/make_rpt.py` | Generators for the semantic model and the report |
| `semantic_models/`, `reports/` | Generated output: don't edit by hand |
| `queries/` | Sample DAX query and a PowerShell runner |
| `results/` | Query output (revenue by month) |
| `domain_context.md`, `data_dictionary.md` | Business rules and the data dictionary |

---

## How to run

1. Create the lakehouses `lh_bronze`, `lh_silver` and `lh_gold` (without schemas) in a Fabric workspace.
2. Upload the `.db` files: `fab cp ./data/<file>.db <workspace>/lh_bronze.Lakehouse/Files/source/`
3. Import the notebooks and the pipeline, and set `lh_bronze` as the default lakehouse.
4. In the workspace Spark settings, turn on **high concurrency for pipelines**.
5. Run `pl_daily`. Each notebook prints `PASS` or `FAIL` at the end.
6. Generate and deploy the model and the report: `python tools/make_sm.py` and `python tools/make_rpt.py`.

No secrets are stored in this repo. Authentication uses `az login` and `fab auth login`.

---

## What I'd add next

- Alerts on a `FAIL` check (Activator or Teams)
- Deployment pipelines (dev → test → prod) and a Variable Library for config
- Row-level security, so each city manager sees only their own city
