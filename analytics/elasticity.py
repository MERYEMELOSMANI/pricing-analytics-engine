"""
Price Elasticity Analysis
--------------------------
Measures how sensitive each product's demand is to its own price changes.

Method:
  For each product, aggregate monthly average price and total quantity sold.
  Then compute the Pearson correlation between price and quantity across months:

    CORR(avg_price, total_qty) → elasticity_score

  Interpretation:
    score < -0.5  : High Elasticity    — raising price noticeably reduces demand
    score < 0     : Moderate Elasticity — some sensitivity
    score ≥ 0     : Inelastic / Premium — demand does not decrease with higher price

Quality filters applied before computing correlation:
  - Minimum 3 months of data per product (ELASTICITY_MIN_MONTHS)
  - Price must have varied across months (STDDEV > ELASTICITY_MIN_STDDEV)
  - Quantity must have varied (STDDEV > 0)
  - CORR() must return a non-null value (requires variance on both sides)

Note: This is a simplified proxy for elasticity. True price elasticity of
demand requires controlled price experiments. This correlation-based approach
captures price sensitivity signals from naturally occurring price variation.
"""

import pandas as pd
from config import ELASTICITY_MIN_MONTHS, ELASTICITY_MIN_STDDEV


def compute_elasticity(con, start_date: str, end_date: str, countries: list) -> pd.DataFrame:
    """
    Compute price elasticity scores per product within a date/country filter.

    Returns
    -------
    pd.DataFrame with columns:
        StockCode, Description_clean, elasticity_score, price_stddev,
        avg_price, avg_monthly_qty, est_annual_revenue, months_observed,
        elasticity_label, confidence
    """
    country_list = "', '".join(countries)

    sql = f"""
    WITH monthly_stats AS (
        SELECT
            StockCode,
            Description_clean,
            DATE_TRUNC('month', InvoiceDate) AS month,
            AVG(Price)    AS avg_price,
            SUM(Quantity) AS total_qty
        FROM transactions
        WHERE IsReturn = 0
          AND PriceIssue = 0
          AND Price > 0
          AND Quantity > 0
          AND IsService = 0
          AND InvoiceDate >= '{start_date}'
          AND InvoiceDate <= '{end_date}'
          AND Country IN ('{country_list}')
        GROUP BY StockCode, Description_clean, DATE_TRUNC('month', InvoiceDate)
    ),
    elasticity AS (
        SELECT
            StockCode,
            Description_clean,
            ROUND(CORR(avg_price, total_qty), 4)          AS elasticity_score,
            ROUND(STDDEV(avg_price), 4)                   AS price_stddev,
            ROUND(AVG(avg_price), 2)                      AS avg_price,
            ROUND(AVG(total_qty), 1)                      AS avg_monthly_qty,
            ROUND(SUM(total_qty) * AVG(avg_price), 2)     AS est_annual_revenue,
            COUNT(*)                                       AS months_observed
        FROM monthly_stats
        GROUP BY StockCode, Description_clean
        HAVING COUNT(*) >= {ELASTICITY_MIN_MONTHS}
          AND STDDEV(avg_price) > {ELASTICITY_MIN_STDDEV}
          AND STDDEV(total_qty) > 0
          AND CORR(avg_price, total_qty) IS NOT NULL
    )
    SELECT *,
        CASE
            WHEN elasticity_score < -0.5 THEN 'High Elasticity'
            WHEN elasticity_score < 0    THEN 'Moderate Elasticity'
            ELSE 'Inelastic / Premium'
        END AS elasticity_label,
        CASE
            WHEN months_observed >= 6 AND price_stddev > 0.1 THEN 'High'
            WHEN months_observed >= 3                        THEN 'Medium'
            ELSE 'Low'
        END AS confidence
    FROM elasticity
    ORDER BY ABS(elasticity_score) DESC
    """

    return con.execute(sql).df()


def compute_price_recommendations(elasticity_df: pd.DataFrame) -> pd.DataFrame:
    """
    Generate a pricing action and estimated revenue impact for each product.

    Logic:
      - High elasticity + above-median price  → "Consider 10% price reduction"
      - Inelastic + below-median price        → "Room to increase price"
      - Moderate elasticity                   → "Monitor — moderate sensitivity"
      - Otherwise                             → "No action needed"

    revenue_impact_10pct estimates the revenue change from a 10% price move,
    using: est_annual_revenue × elasticity_score × 0.10

    Only includes products with High or Medium confidence elasticity scores.
    """
    df = elasticity_df[elasticity_df["confidence"].isin(["High", "Medium"])].copy()

    median_price = df["avg_price"].median()

    def suggest(row):
        if row["elasticity_score"] < -0.7 and row["avg_price"] > median_price:
            return "Consider 10% price reduction"
        elif row["elasticity_score"] >= 0 and row["avg_price"] < median_price:
            return "Room to increase price"
        elif -0.7 <= row["elasticity_score"] < 0:
            return "Monitor — moderate sensitivity"
        else:
            return "No action needed"

    df["suggested_action"] = df.apply(suggest, axis=1)
    df["revenue_impact_10pct"] = (
        df["est_annual_revenue"] * df["elasticity_score"] * 0.10
    ).round(2)

    return df[["Description_clean", "elasticity_score", "avg_price",
               "avg_monthly_qty", "confidence", "elasticity_label",
               "suggested_action", "revenue_impact_10pct"]]
