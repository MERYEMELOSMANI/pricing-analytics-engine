"""
ABC-XYZ Product Classification
-------------------------------
Classifies every product along two independent dimensions:

  ABC — revenue contribution
    A : top products that together make up 80% of total revenue
    B : next tier, cumulative 80–95% of revenue
    C : everything else (bottom 5% of revenue contribution)

  XYZ — demand predictability (Coefficient of Variation = stddev / mean)
    X : CV ≤ 0.50  — stable, predictable demand month to month
    Y : CV ≤ 1.00  — variable demand (seasonal or promotional spikes)
    Z : CV > 1.00  — unpredictable / erratic demand

The combined label (e.g. "AX" = Star Product, "CZ" = Problem Product)
gives a clear inventory and pricing action per product.

Thresholds are configurable in config.py.
"""

import pandas as pd
from config import ABC_A_THRESHOLD, ABC_B_THRESHOLD, XYZ_X_THRESHOLD, XYZ_Y_THRESHOLD


def compute_abc_xyz(con) -> pd.DataFrame:
    """
    Classify all non-service products by revenue contribution and demand variability.

    Uses two separate SQL queries:
      1. ABC: cumulative SUM() OVER() window to rank by revenue share
      2. XYZ: monthly quantity aggregation → STDDEV/AVG per product

    Returns
    -------
    pd.DataFrame with columns:
        StockCode, Description_clean, total_revenue, cumulative_pct,
        abc, avg_qty, std_qty, cv, xyz, abc_xyz
    """
    abc_sql = """
    WITH product_revenue AS (
        SELECT
            StockCode,
            Description_clean,
            ROUND(SUM(LineRevenue), 2) AS total_revenue
        FROM transactions
        WHERE IsReturn = 0
          AND Price > 0
          AND IsService = 0
          AND LENGTH(StockCode) > 2
        GROUP BY StockCode, Description_clean
    ),
    ranked AS (
        SELECT *,
            SUM(total_revenue) OVER (ORDER BY total_revenue DESC
                                     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                / SUM(total_revenue) OVER () AS cumulative_pct
        FROM product_revenue
    )
    SELECT StockCode, Description_clean, total_revenue, cumulative_pct
    FROM ranked
    ORDER BY total_revenue DESC
    """

    xyz_sql = """
    WITH monthly_qty AS (
        SELECT
            StockCode,
            DATE_TRUNC('month', InvoiceDate) AS month,
            SUM(Quantity) AS qty
        FROM transactions
        WHERE IsReturn = 0
          AND Price > 0
          AND IsService = 0
          AND LENGTH(StockCode) > 2
        GROUP BY StockCode, DATE_TRUNC('month', InvoiceDate)
    ),
    variability AS (
        SELECT
            StockCode,
            AVG(qty)                                         AS avg_qty,
            STDDEV(qty)                                      AS std_qty,
            ROUND(STDDEV(qty) / NULLIF(AVG(qty), 0), 3)     AS cv
        FROM monthly_qty
        GROUP BY StockCode
        HAVING COUNT(*) >= 3
    )
    SELECT StockCode, avg_qty, std_qty, cv
    FROM variability
    """

    abc = con.execute(abc_sql).df()
    xyz = con.execute(xyz_sql).df()

    abc["abc"] = abc["cumulative_pct"].apply(
        lambda x: "A" if x <= ABC_A_THRESHOLD else ("B" if x <= ABC_B_THRESHOLD else "C")
    )

    xyz["xyz"] = xyz["cv"].apply(
        lambda x: "X" if x <= XYZ_X_THRESHOLD else ("Y" if x <= XYZ_Y_THRESHOLD else "Z")
    )

    df = abc.merge(xyz[["StockCode", "cv", "xyz"]], on="StockCode", how="left")
    df["xyz"] = df["xyz"].fillna("Z")
    df["abc_xyz"] = df["abc"] + df["xyz"]
    return df


def abc_xyz_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate by abc_xyz class — product count, total revenue, avg CV."""
    return (
        df.groupby("abc_xyz")
        .agg(
            product_count=("StockCode", "count"),
            total_revenue=("total_revenue", "sum"),
            avg_cv=("cv", "mean"),
        )
        .round(2)
        .reset_index()
        .sort_values("total_revenue", ascending=False)
    )
