"""
Customer Lifetime Value (CLV)
-----------------------------
Estimates how much revenue each customer is worth over their active lifetime
using a simplified historical CLV formula:

    CLV = avg_order_value × purchase_frequency × months_active

Where:
    avg_order_value   = total_revenue / total_orders
    purchase_frequency = total_orders / months_active

This is a historical (backward-looking) CLV — it measures what a customer
has actually contributed, not a probabilistic future projection.

Customers are then tiered into Low / Mid / High Value using percentile
cutoffs defined in config.py (CLV_MID_TIER, CLV_TOP_TIER).
"""

import pandas as pd
from config import CLV_TOP_TIER, CLV_MID_TIER


def compute_clv(con) -> pd.DataFrame:
    """
    Compute historical CLV for all customers with at least one purchase.

    Returns
    -------
    pd.DataFrame with columns:
        customer_id, first_purchase, last_purchase, total_revenue,
        total_orders, months_active, avg_order_value, purchase_frequency,
        clv (£), clv_tier (Low / Mid / High Value)
    """
    sql = """
    WITH orders AS (
        SELECT "Customer ID", Invoice, InvoiceDate, LineRevenue
        FROM transactions
        WHERE IsReturn = 0
          AND HasCustomerID = 1
          AND Price > 0
    ),
    metrics AS (
        SELECT
            "Customer ID",
            MIN(InvoiceDate)::DATE                                          AS first_purchase,
            MAX(InvoiceDate)::DATE                                          AS last_purchase,
            ROUND(SUM(LineRevenue), 2)                                      AS total_revenue,
            COUNT(DISTINCT Invoice)                                         AS total_orders,
            DATEDIFF('month', MIN(InvoiceDate)::DATE,
                              MAX(InvoiceDate)::DATE) + 1                   AS months_active
        FROM orders
        GROUP BY "Customer ID"
    ),
    clv_calc AS (
        SELECT *,
            ROUND(total_revenue / total_orders, 2)                         AS avg_order_value,
            ROUND(total_orders * 1.0 / months_active, 3)                   AS purchase_frequency,
            ROUND((total_revenue / total_orders)
                  * (total_orders * 1.0 / months_active)
                  * months_active, 2)                                       AS clv
        FROM metrics
    )
    SELECT * FROM clv_calc
    """

    df = con.execute(sql).df()
    df = df.rename(columns={"Customer ID": "customer_id"})

    try:
        df["clv_tier"] = pd.qcut(
            df["clv"],
            q=[0, CLV_MID_TIER, CLV_TOP_TIER, 1.0],
            labels=["Low Value", "Mid Value", "High Value"],
            duplicates="drop",
        )
    except ValueError:
        # Too few distinct CLV values to split into 3 tiers (small customer base) —
        # qcut can't assign 3 labels once duplicate bin edges collapse.
        df["clv_tier"] = pd.Categorical(
            ["Mid Value"] * len(df), categories=["Low Value", "Mid Value", "High Value"]
        )
    return df


def clv_summary(clv_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate CLV output by tier for dashboard summary cards."""
    return (
        clv_df.groupby("clv_tier", observed=True)
        .agg(
            customer_count=("customer_id", "count"),
            avg_clv=("clv", "mean"),
            total_revenue=("total_revenue", "sum"),
            avg_orders=("total_orders", "mean"),
        )
        .round(2)
        .reset_index()
    )
