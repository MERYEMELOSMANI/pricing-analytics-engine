from analytics.rfm import compute_rfm, segment_summary, SEGMENT_MAP


def test_excludes_customers_below_min_transactions(con):
    rfm_df = compute_rfm(con, "2023-07-01")
    # customer 103 has exactly one order and must be dropped by RFM_MIN_TRANSACTIONS
    assert 103 not in rfm_df["customer_id"].tolist()
    assert {101, 102} == set(rfm_df["customer_id"].tolist())


def test_return_lines_excluded_from_monetary_and_frequency(con):
    rfm_df = compute_rfm(con, "2023-07-01")
    cust101 = rfm_df[rfm_df["customer_id"] == 101].iloc[0]
    # 6 non-return orders of qty 20 @ price 10; the return line must not count
    assert cust101["frequency"] == 6
    assert cust101["monetary"] == 1200.0


def test_scores_and_labels_are_well_formed(con):
    rfm_df = compute_rfm(con, "2023-07-01")
    assert set(rfm_df["rfm_score"].str.len()) == {3}
    valid_labels = set(SEGMENT_MAP.values()) | {"Potential"}
    assert set(rfm_df["rfm_label"]).issubset(valid_labels)


def test_segment_summary_adds_up(con):
    rfm_df = compute_rfm(con, "2023-07-01")
    seg_df = segment_summary(rfm_df)
    assert seg_df["customer_count"].sum() == len(rfm_df)
    assert round(seg_df["pct_of_customers"].sum(), 1) == 100.0
