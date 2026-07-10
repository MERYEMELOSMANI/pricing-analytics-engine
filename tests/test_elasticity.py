import pandas as pd

from analytics.elasticity import compute_elasticity, compute_price_recommendations


def test_flat_price_product_has_no_signal(con):
    df = compute_elasticity(con, "2023-01-01", "2023-12-31", ["United Kingdom", "France"])
    # product 10001 never changes price, so CORR(avg_price, total_qty) is
    # undefined and it must be dropped, not crash the query
    assert "10001" not in df["StockCode"].tolist()


def test_volatile_product_reads_as_elastic(con):
    df = compute_elasticity(con, "2023-01-01", "2023-12-31", ["United Kingdom", "France"])
    row = df[df["StockCode"] == "20002"].iloc[0]
    assert row["elasticity_score"] < 0
    assert row["months_observed"] == 6
    assert row["confidence"] in {"High", "Medium"}


def test_single_month_product_excluded_for_insufficient_history(con):
    df = compute_elasticity(con, "2023-01-01", "2023-12-31", ["United Kingdom", "France"])
    assert "30003" not in df["StockCode"].tolist()


def _row(elasticity_score, avg_price, confidence="High"):
    return dict(
        Description_clean="Test product",
        elasticity_score=elasticity_score,
        avg_price=avg_price,
        avg_monthly_qty=10,
        months_observed=6,
        confidence=confidence,
        elasticity_label="x",
        est_annual_revenue=1000.0,
    )


def test_recommendation_rules():
    df = pd.DataFrame([
        _row(-0.9, 20.0),   # elastic, priced above median -> cut price
        _row(0.2, 5.0),     # inelastic, priced below median -> raise price
        _row(-0.3, 12.0),   # moderate -> monitor
        _row(0.9, 30.0),    # inelastic but already priced above median -> no action
    ])
    rec = compute_price_recommendations(df)
    actions = rec["suggested_action"].tolist()
    assert "Consider 10% price reduction" in actions
    assert "Room to increase price" in actions
    assert "Monitor — moderate sensitivity" in actions
    assert "No action needed" in actions


def test_recommendation_impact_formula():
    df = pd.DataFrame([_row(-0.5, 20.0)])
    rec = compute_price_recommendations(df)
    assert rec.iloc[0]["revenue_impact_10pct"] == round(1000.0 * -0.5 * 0.10, 2)


def test_low_confidence_rows_are_dropped():
    df = pd.DataFrame([_row(-0.9, 20.0, confidence="Low")])
    rec = compute_price_recommendations(df)
    assert rec.empty
