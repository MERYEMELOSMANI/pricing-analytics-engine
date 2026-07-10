import duckdb
import pandas as pd

from analytics.clv import compute_clv, clv_summary


def test_includes_every_customer_with_a_purchase(con):
    clv_df = compute_clv(con)
    # customer 103 only has one order and no RFM-style minimum applies to CLV
    assert {101, 102, 103} == set(clv_df["customer_id"].tolist())


def test_clv_tier_always_assigned(con):
    clv_df = compute_clv(con)
    assert clv_df["clv_tier"].notna().all()
    assert set(clv_df["clv_tier"]).issubset({"Low Value", "Mid Value", "High Value"})


def test_clv_summary_customer_counts_match(con):
    clv_df = compute_clv(con)
    summary = clv_summary(clv_df)
    assert summary["customer_count"].sum() == len(clv_df)


def test_clv_tier_does_not_crash_on_degenerate_distribution():
    # Two customers with identical CLV collapse pd.qcut's bin edges to fewer
    # than 3 unique values, which previously raised
    # "Bin labels must be one fewer than the number of bin edges".
    df = pd.DataFrame([
        dict(Invoice="X1", **{"Customer ID": 1}, InvoiceDate="2023-01-01",
             LineRevenue=100.0, IsReturn=0, HasCustomerID=1, Price=100.0),
        dict(Invoice="X2", **{"Customer ID": 2}, InvoiceDate="2023-01-01",
             LineRevenue=100.0, IsReturn=0, HasCustomerID=1, Price=100.0),
    ])
    c = duckdb.connect(":memory:")
    c.execute("CREATE TABLE transactions AS SELECT * FROM df")
    clv_df = compute_clv(c)
    c.close()
    assert len(clv_df) == 2
    assert clv_df["clv_tier"].notna().all()
