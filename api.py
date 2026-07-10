"""
FastAPI Backend — Pricing Analytics Engine
------------------------------------------
Serves 10 REST endpoints backed by DuckDB analytical queries.
All endpoints that accept filters take these query parameters:
  start     : ISO date string (e.g. "2010-01-01")
  end       : ISO date string (e.g. "2011-12-09")
  countries : comma-separated country names (e.g. "United Kingdom,France")

Endpoints
---------
GET /                       → serves static/index.html (the dashboard)
GET /api/filters            → min/max dates and available countries
GET /api/kpis               → revenue, orders, customers, AOV, return rate
GET /api/revenue            → monthly revenue per country with MoM growth
GET /api/top-products       → top 12 products by revenue
GET /api/country-revenue    → revenue breakdown by country
GET /api/rfm                → RFM segment summary + customer sample
GET /api/clv                → CLV summary by tier + histogram data
GET /api/abc-xyz            → product classification summary + full product list
GET /api/elasticity         → price elasticity scores + price recommendations
GET /api/forecast           → Prophet revenue forecast for a given country

Start the server:
    python api.py
    → http://localhost:8000
"""

from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import duckdb
import pandas as pd
import numpy as np
from pathlib import Path

from config import DB_PATH
from analytics.rfm import compute_rfm, segment_summary
from analytics.clv import compute_clv, clv_summary
from analytics.abc_xyz import compute_abc_xyz, abc_xyz_summary
from analytics.elasticity import compute_elasticity, compute_price_recommendations
from analytics.forecast import compute_forecast

app = FastAPI(title="Pricing Engine")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

STATIC = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")


def con():
    return duckdb.connect(str(DB_PATH), read_only=True)


def clean(df: pd.DataFrame):
    return df.replace({np.nan: None, np.inf: None, -np.inf: None})


def rows(df: pd.DataFrame):
    return clean(df).to_dict(orient="records")


# ── Root ─────────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return FileResponse(str(STATIC / "index.html"))


# ── Filters ───────────────────────────────────────────────────────────────────
@app.get("/api/filters")
def get_filters():
    with con() as c:
        b = c.execute("SELECT MIN(InvoiceDate)::DATE AS lo, MAX(InvoiceDate)::DATE AS hi FROM transactions WHERE IsReturn=0").df()
        countries = c.execute("SELECT DISTINCT Country FROM transactions WHERE IsReturn=0 ORDER BY Country").df()["Country"].tolist()
    return {"min_date": str(b["lo"][0]), "max_date": str(b["hi"][0]), "countries": countries}


# ── KPIs ──────────────────────────────────────────────────────────────────────
@app.get("/api/kpis")
def get_kpis(start: date, end: date, countries: str):
    cl = countries.split(",")
    with con() as c:
        df = c.execute("""
            SELECT
                ROUND(SUM(CASE WHEN IsReturn=0 THEN LineRevenue ELSE 0 END),0)          AS revenue,
                COUNT(DISTINCT CASE WHEN IsReturn=0 THEN Invoice END)                   AS orders,
                COUNT(DISTINCT CASE WHEN IsReturn=0 THEN "Customer ID" END)             AS customers,
                ROUND(SUM(CASE WHEN IsReturn=0 THEN LineRevenue ELSE 0 END)
                    / NULLIF(COUNT(DISTINCT CASE WHEN IsReturn=0 THEN Invoice END),0),2) AS aov,
                ROUND(100.0 * SUM(IsReturn) / COUNT(*),2)                               AS return_rate
            FROM transactions
            WHERE InvoiceDate>=? AND InvoiceDate<=? AND Country = ANY(?)
        """, [start, end, cl]).df()
    return rows(df)[0]


# ── Revenue ───────────────────────────────────────────────────────────────────
@app.get("/api/revenue")
def get_revenue(start: date, end: date, countries: str):
    cl = countries.split(",")
    with con() as c:
        df = c.execute("""
            WITH base AS (
                SELECT DATE_TRUNC('month',InvoiceDate)::DATE AS month,
                       Country, SUM(LineRevenue) AS revenue,
                       COUNT(DISTINCT "Customer ID") AS customers
                FROM transactions
                WHERE IsReturn=0 AND Price>0 AND Quantity>0
                  AND InvoiceDate>=? AND InvoiceDate<=?
                  AND Country = ANY(?)
                GROUP BY 1,2
            )
            SELECT month::VARCHAR AS month, Country, ROUND(revenue,2) AS revenue, customers,
                   ROUND(100.0*(revenue - LAG(revenue) OVER (PARTITION BY Country ORDER BY month))
                         / NULLIF(LAG(revenue) OVER (PARTITION BY Country ORDER BY month),0),1) AS mom_pct
            FROM base ORDER BY month, revenue DESC
        """, [start, end, cl]).df()
    return rows(df)


@app.get("/api/top-products")
def get_top_products(start: date, end: date, countries: str):
    cl = countries.split(",")
    with con() as c:
        df = c.execute("""
            SELECT Description_clean AS name, ROUND(SUM(LineRevenue),2) AS revenue
            FROM transactions
            WHERE IsReturn=0 AND Price>0 AND Quantity>0
              AND InvoiceDate>=? AND InvoiceDate<=?
              AND Country = ANY(?)
            GROUP BY Description_clean ORDER BY revenue DESC LIMIT 12
        """, [start, end, cl]).df()
    return rows(df)


@app.get("/api/country-revenue")
def get_country_revenue(start: date, end: date, countries: str):
    cl = countries.split(",")
    with con() as c:
        df = c.execute("""
            SELECT Country, ROUND(SUM(LineRevenue),2) AS revenue
            FROM transactions
            WHERE IsReturn=0 AND Price>0 AND Quantity>0
              AND InvoiceDate>=? AND InvoiceDate<=?
              AND Country = ANY(?)
            GROUP BY Country ORDER BY revenue DESC LIMIT 10
        """, [start, end, cl]).df()
    return rows(df)


# ── Customers ─────────────────────────────────────────────────────────────────
@app.get("/api/rfm")
def get_rfm(end: date):
    with con() as c:
        rfm_df = compute_rfm(c, str(end))
        seg_df = segment_summary(rfm_df)
    return {"segments": rows(seg_df), "sample": rows(rfm_df.head(500))}


@app.get("/api/clv")
def get_clv():
    with con() as c:
        clv_df  = compute_clv(c)
        clv_sum = clv_summary(clv_df)
    valid = clv_df["clv"].dropna()
    hist, edges = np.histogram(valid, bins=40)
    return {
        "summary":   rows(clv_sum),
        "histogram": {"labels": [f"£{int(e)}" for e in edges[:-1]], "values": hist.tolist()},
    }


# ── Products ──────────────────────────────────────────────────────────────────
@app.get("/api/abc-xyz")
def get_abc_xyz():
    with con() as c:
        abc_df  = compute_abc_xyz(c)
        abc_sum = abc_xyz_summary(abc_df)
    return {"summary": rows(abc_sum), "products": rows(abc_df.head(300))}


# ── Elasticity + Recommendations ──────────────────────────────────────────────
@app.get("/api/elasticity")
def get_elasticity(start: date, end: date, countries: str):
    with con() as c:
        el_df = compute_elasticity(c, str(start), str(end), countries.split(","))
    rec_df = compute_price_recommendations(el_df)
    return {"elasticity": rows(el_df.head(300)), "recommendations": rows(rec_df)}


# ── Forecast ──────────────────────────────────────────────────────────────────
@app.get("/api/forecast")
def get_forecast(country: str):
    try:
        with con() as c:
            result = compute_forecast(c, country)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    hist = result["history"].copy()
    fore = result["forecast"].copy()
    hist["date"] = hist["date"].astype(str)
    fore["date"] = fore["date"].astype(str)
    return {"history": rows(hist), "forecast": rows(fore)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
