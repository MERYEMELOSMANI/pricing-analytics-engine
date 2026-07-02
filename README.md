# Dynamic Pricing Analytics Engine

> An end-to-end analytics tool that turns 1 million raw e-commerce transactions into actionable pricing and customer decisions — served through a custom-built web dashboard.

Built with **DuckDB · FastAPI · Prophet · Chart.js** on the [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) dataset (UCI ML Repository).

---

## The Problem

A UK-based gift retailer has 1M+ transactions across 2 years and 40 countries.  
Their data team can pull revenue reports — but they cannot answer:

- Which customers are about to churn, and which ones are worth saving?
- Which products should we raise the price on, and which ones will lose sales if we do?
- What will revenue look like next quarter?
- Which products are secretly destroying margin through returns?

This project answers all of those questions from a single SQL database.

---

## Features

| Module | Business Question Answered | Key Technique |
|---|---|---|
| **RFM Segmentation** | Who are our best customers? Who is about to leave? | `NTILE()` window function — quartile scoring on Recency, Frequency, Monetary |
| **Customer Lifetime Value** | How much is each customer worth over their lifetime? | 3-CTE model: avg order value × purchase frequency × months active |
| **ABC-XYZ Classification** | Which products drive 80% of revenue? Which have chaotic demand? | Cumulative revenue % (ABC) + Coefficient of Variation `STDDEV/AVG` (XYZ) |
| **Price Elasticity** | If I raise the price of Product X, will demand drop? By how much? | `CORR(avg_price, total_qty)` over monthly aggregates per product |
| **Price Recommendations** | Which products should I reprice right now? What's the revenue impact? | Rule engine on elasticity score + estimated revenue impact at ±10% |
| **Revenue Forecast** | What will next month's revenue look like? | Facebook Prophet — multiplicative seasonality, monthly frequency |

---

## Tech Stack

**Backend**
- [DuckDB](https://duckdb.org/) — in-process OLAP SQL engine. All analytical queries run in milliseconds against a 22 MB local database derived from 1M rows of Excel data.
- [FastAPI](https://fastapi.tiangolo.com/) — REST API layer serving 10 endpoints with live filter support (date range, country)
- [Prophet](https://facebook.github.io/prophet/) — time series forecasting with confidence intervals
- [Pandas](https://pandas.pydata.org/) — Excel ingestion, type coercion, histogram binning

**Frontend** — built from scratch, no UI framework
- Pure HTML + CSS + JavaScript
- [Chart.js 4.4](https://www.chartjs.org/) — line, bar, doughnut, bubble, and scatter charts
- Custom dark design system with CSS variables and glassmorphism cards

---

## Project Structure

```
├── load_data.py              # One-time ETL: Excel → DuckDB (handles 1M rows, ~2 min)
├── api.py                    # FastAPI: 10 REST endpoints with filter params
├── config.py                 # All thresholds and constants in one place
├── requirements.txt
│
├── analytics/
│   ├── rfm.py                # RFM segmentation — NTILE scoring + segment labelling
│   ├── clv.py                # Customer Lifetime Value — 3-CTE purchase model
│   ├── abc_xyz.py            # ABC (revenue share) + XYZ (demand variability) per product
│   ├── elasticity.py         # Price sensitivity — CORR() over monthly price/qty
│   └── forecast.py           # Prophet revenue forecast — next 3 months
│
├── static/
│   ├── index.html            # Dashboard layout: sidebar, topbar, 6 analytical sections
│   ├── style.css             # Dark design system — CSS custom properties, glassmorphism
│   └── app.js                # All chart rendering, API calls, filter state management
│
└── sql/                      # Standalone SQL queries (runnable directly in DuckDB)
    ├── 01_price_elasticity.sql
    ├── 02_margin_leakage.sql
    ├── 03_cohort_retention.sql
    └── 04_revenue_overview.sql
```

---

## Dashboard

The dashboard has 6 sections, each with plain-language insight cards at the top so a non-technical user can read the output and know what to do.

| Section | What You See |
|---|---|
| **Overview** | Revenue trend over time, top 12 products, revenue by country |
| **Customers** | Customer segments (Champions, At Risk, Lost...), lifetime value distribution |
| **Products** | Every product named and classified (Star Products, Problem Products, etc.) with search and category filter |
| **Price Elasticity** | Bubble chart: price sensitivity per product with confidence level |
| **Recommendations** | Actionable price changes with estimated revenue impact in £ |
| **Forecast** | 3-month revenue forecast with confidence band |

---

## Key SQL Patterns

```sql
-- RFM: rank customers into quartiles on three behavioural dimensions
SELECT *,
    NTILE(4) OVER (ORDER BY recency   DESC) AS r_score,
    NTILE(4) OVER (ORDER BY frequency ASC)  AS f_score,
    NTILE(4) OVER (ORDER BY monetary  ASC)  AS m_score
FROM customer_metrics;

-- ABC: identify which products make up the top 80% of revenue
SUM(total_revenue) OVER (
    ORDER BY total_revenue DESC
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
) / SUM(total_revenue) OVER () AS cumulative_pct

-- XYZ: measure how predictable a product's demand is
ROUND(STDDEV(monthly_qty) / NULLIF(AVG(monthly_qty), 0), 3) AS cv

-- Price elasticity: statistical correlation between price and demand
CORR(avg_price, total_qty) AS elasticity_score

-- Month-over-month growth per country
LAG(revenue) OVER (PARTITION BY Country ORDER BY month) AS prev_month_revenue

-- Cohort retention: days since a customer's first order
DATEDIFF('month', first_purchase_date, current_activity_date) AS months_since_acquisition
```

---

## Dataset

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) — UCI ML Repository

| | |
|---|---|
| Rows | 1,067,371 transactions |
| Period | December 2009 – December 2011 |
| Source | UK-based online gift retailer |
| Countries | 40+ |
| Columns | `Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country` |

> The dataset file is excluded from this repo (115 MB Excel file). Download it from the UCI link above and place it in the project root as `online_retail_II.xlsx`.

---

## Setup

```bash
# 1. Clone the repository
git clone https://github.com/MERYEMELOSMANI/pricing-analytics-engine.git
cd pricing-analytics-engine

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download the dataset from UCI and place it in the project root:
#    online_retail_II.xlsx

# 4. Build the DuckDB database (run once — reads both Excel sheets, ~2 minutes)
python load_data.py

# 5. Start the API server
python api.py

# 6. Open the dashboard
#    http://localhost:8000
```

---

## Design Decisions

**Why DuckDB instead of PostgreSQL or SQLite?**  
DuckDB is purpose-built for analytical queries on columnar data. Running `CORR()`, `NTILE()`, and `SUM() OVER()` window functions on 1M rows takes under 200ms locally — no server setup required.

**Why FastAPI instead of Streamlit?**  
Streamlit is fast to prototype but produces identical-looking dashboards. FastAPI + vanilla JS gives full design control and demonstrates both backend API design and frontend skills separately.

**Why Prophet for forecasting?**  
The dataset has strong yearly seasonality (gift retail peaks in Q4). Prophet handles this natively with multiplicative seasonality mode and produces calibrated confidence intervals without hyperparameter tuning.

**Why plain-language insights?**  
Analytics tools that show data without interpretation put the burden on the user. Every section summarises the key finding in one sentence — e.g. "42 products lose demand when prices rise. Avoid raising prices on these."
