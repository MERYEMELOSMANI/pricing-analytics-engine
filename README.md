# Dynamic Pricing Analytics Engine

An end-to-end pricing intelligence tool built on **1M+ real e-commerce transactions**.  
Turns raw sales data into actionable pricing and customer decisions — with a custom-built web dashboard.

---

## What It Does

| Business Question | How It's Answered |
|---|---|
| Which customers are about to leave? | RFM segmentation using SQL window functions (`NTILE`, `DATEDIFF`) |
| How much is each customer worth long-term? | Customer Lifetime Value (CLV) via 3-CTE purchase frequency model |
| Which products drive 80% of revenue? | ABC-XYZ classification — cumulative revenue % + demand variability (`STDDEV/AVG`) |
| If I raise a product's price, will I sell less? | Price elasticity using `CORR(avg_price, total_qty)` over monthly aggregates |
| What will revenue look like next 3 months? | Facebook Prophet time series forecast with confidence intervals |
| Which products should I reprice right now? | Automated recommendations with estimated revenue impact |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Data storage | **DuckDB** — in-process OLAP SQL (window functions, CTEs, `CORR`, `DATE_TRUNC`) |
| Data processing | **Pandas** — Excel ingestion, type coercion, histogram binning |
| Forecasting | **Prophet** — multiplicative seasonality, monthly frequency |
| Backend API | **FastAPI** — REST endpoints with live filter support |
| Frontend | **Pure HTML + CSS + JavaScript** — no frameworks, custom design system |
| Charts | **Chart.js 4.4** — line, bar, doughnut, bubble, scatter |

---

## Project Structure

```
├── load_data.py              # Loads Excel → transactions.duckdb (run once)
├── api.py                    # FastAPI backend — 10 REST endpoints
├── config.py                 # All thresholds and constants
├── requirements.txt
│
├── analytics/
│   ├── rfm.py                # RFM segmentation (Champions, At Risk, Lost...)
│   ├── clv.py                # Customer Lifetime Value per customer
│   ├── abc_xyz.py            # Product classification by revenue + demand
│   ├── elasticity.py         # Price sensitivity per product
│   └── forecast.py           # Revenue forecast — next 3 months
│
├── static/
│   ├── index.html            # Dashboard shell — sidebar, topbar, 6 sections
│   ├── style.css             # Dark design system — glassmorphism, CSS variables
│   └── app.js                # All chart logic, API fetching, filter state
│
└── sql/                      # Standalone SQL queries (portfolio reference)
    ├── 01_price_elasticity.sql
    ├── 02_margin_leakage.sql
    ├── 03_cohort_retention.sql
    └── 04_revenue_overview.sql
```

---

## Dashboard Sections

**Overview** — Revenue trend by month, top 12 products by revenue, country breakdown

**Customers** — Customer groups (Champions, At Risk, Lost, New...), lifetime value distribution

**Products** — Every product classified and named: Star Products, Core Products, Problem Products etc. Filterable by category with search.

**Price Elasticity** — Bubble chart: which products lose demand when prices rise, which are price-insensitive

**Recommendations** — Actionable price changes per product with estimated revenue impact (£)

**Forecast** — Revenue projection for the next 3 months with confidence band

---

## Dataset

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) — UCI ML Repository

- 1,067,371 transactions · Dec 2009 – Dec 2011
- UK-based gift retailer selling to 40+ countries
- Columns: `Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country`

> The Excel file is excluded from this repo (115 MB). Download from the UCI link above and place it at `online_retail_II.xlsx` in the project root.

---

## Setup & Run

```bash
# 1. Clone and install dependencies
git clone <your-repo-url>
cd <project-folder>
pip install -r requirements.txt

# 2. Download the dataset from UCI and place it in the project root as:
#    online_retail_II.xlsx

# 3. Load data into DuckDB (run once — takes ~2 minutes)
python load_data.py

# 4. Start the API server
python api.py

# 5. Open the dashboard
#    http://localhost:8000
```

---

## Key SQL Patterns

```sql
-- RFM scoring: quartile ranking per metric
NTILE(4) OVER (ORDER BY recency DESC)   AS r_score,
NTILE(4) OVER (ORDER BY frequency ASC)  AS f_score,
NTILE(4) OVER (ORDER BY monetary ASC)   AS m_score

-- ABC classification: cumulative revenue percentage
SUM(total_revenue) OVER (ORDER BY total_revenue DESC
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
    / SUM(total_revenue) OVER () AS cumulative_pct

-- XYZ classification: demand variability (coefficient of variation)
ROUND(STDDEV(qty) / NULLIF(AVG(qty), 0), 3) AS cv

-- Price elasticity: correlation of price vs demand
CORR(avg_price, total_qty) AS elasticity_score

-- Month-over-month growth per country
LAG(revenue) OVER (PARTITION BY Country ORDER BY month) AS prev_revenue

-- Customer Lifetime Value
(total_revenue / total_orders) * (total_orders / months_active) * months_active AS clv
```
