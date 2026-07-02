import pandas as pd
from config import CLV_TOP_TIER, CLV_MID_TIER


def compute_clv(con) -> pd.DataFrame:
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

    df["clv_tier"] = pd.qcut(
        df["clv"],
        q=[0, CLV_MID_TIER, CLV_TOP_TIER, 1.0],
        labels=["Low Value", "Mid Value", "High Value"],
        duplicates="drop",
    )
    return df


def clv_summary(clv_df: pd.DataFrame) -> pd.DataFrame:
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
