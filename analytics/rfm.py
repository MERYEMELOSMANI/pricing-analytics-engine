import pandas as pd
from config import RFM_QUARTILES, RFM_MIN_TRANSACTIONS



SEGMENT_MAP = {
    "444": "Champion",  "443": "Champion",
    "434": "Champion",  "344": "Champion",
    "433": "Loyal",     "343": "Loyal",
    "334": "Loyal",     "333": "Loyal",
    "411": "New Customer", "412": "New Customer",
    "421": "New Customer", "422": "New Customer",
    "311": "At Risk",   "312": "At Risk",
    "211": "At Risk",   "212": "At Risk",
    "111": "Lost",      "112": "Lost",
    "121": "Lost",      "122": "Lost",
    "131": "Hibernating", "132": "Hibernating",
    "141": "Hibernating", "142": "Hibernating",
}

def compute_rfm(con, as_of_date: str) -> pd.DataFrame:
    sql = f"""
    WITH raw AS (
        SELECT "Customer ID", InvoiceDate, LineRevenue, Invoice
        FROM transactions
        WHERE IsReturn = 0
          AND HasCustomerID = 1
          AND Price > 0
    ),
    metrics AS (
        SELECT
            "Customer ID",
            DATEDIFF('day', MAX(InvoiceDate)::DATE, '{as_of_date}'::DATE) AS recency,
            COUNT(DISTINCT Invoice)                                         AS frequency,
            ROUND(SUM(LineRevenue), 2)                                      AS monetary
        FROM raw
        GROUP BY "Customer ID"
        HAVING COUNT(DISTINCT Invoice) >= {RFM_MIN_TRANSACTIONS}
    ),
    scored AS (
        SELECT *,
            NTILE({RFM_QUARTILES}) OVER (ORDER BY recency  DESC) AS r_score,
            NTILE({RFM_QUARTILES}) OVER (ORDER BY frequency ASC)  AS f_score,
            NTILE({RFM_QUARTILES}) OVER (ORDER BY monetary  ASC)  AS m_score
        FROM metrics
    )
    SELECT *,
        CONCAT(r_score, f_score, m_score) AS rfm_score
    FROM scored
    """

    df = con.execute(sql).df()
    df = df.rename(columns={"Customer ID": "customer_id"})
    df["rfm_label"] = df["rfm_score"].map(SEGMENT_MAP).fillna("Potential")
    return df

def segment_summary(rfm_df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        rfm_df.groupby("rfm_label")
        .agg(
            customer_count=("customer_id", "count"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
        )
        .reset_index()
    )
    summary["pct_of_customers"] = (
        summary["customer_count"] / summary["customer_count"].sum() * 100
    ).round(1)
    return summary.sort_values("customer_count", ascending=False)
