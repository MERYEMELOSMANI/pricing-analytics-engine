import pandas as pd
from config import ELASTICITY_MIN_MONTHS, ELASTICITY_MIN_STDDEV


def compute_elasticity(con, start_date: str, end_date: str, countries: list) -> pd.DataFrame:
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
