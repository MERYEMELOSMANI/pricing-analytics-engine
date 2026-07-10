from analytics.abc_xyz import compute_abc_xyz, abc_xyz_summary


def test_every_product_classified(con):
    df = compute_abc_xyz(con)
    assert set(df["StockCode"]) == {"10001", "20002", "30003"}
    assert set(df["abc"]).issubset({"A", "B", "C"})
    assert set(df["xyz"]).issubset({"X", "Y", "Z"})


def test_stable_demand_product_is_x(con):
    df = compute_abc_xyz(con)
    # product 10001 sells a constant 20 units every month -> zero variance
    row = df[df["StockCode"] == "10001"].iloc[0]
    assert row["xyz"] == "X"
    assert row["cv"] == 0


def test_single_month_product_falls_back_to_z(con):
    df = compute_abc_xyz(con)
    # product 30003 only has one month of sales, not enough for its own
    # STDDEV/AVG calculation, so it must fall back to the unpredictable class
    row = df[df["StockCode"] == "30003"].iloc[0]
    assert row["xyz"] == "Z"
    assert row["cv"] is None or row["cv"] != row["cv"]  # NaN


def test_summary_revenue_matches_detail(con):
    df = compute_abc_xyz(con)
    summary = abc_xyz_summary(df)
    assert round(summary["total_revenue"].sum(), 2) == round(df["total_revenue"].sum(), 2)
    assert summary["product_count"].sum() == len(df)
