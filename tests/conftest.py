import duckdb
import pandas as pd
import pytest


def _build_transactions() -> pd.DataFrame:
    """
    Small synthetic dataset covering the edge cases the analytics modules
    need to handle correctly:
      - Product 10001: constant monthly quantity/price -> stable demand (XYZ=X),
        zero price variance -> must be excluded from elasticity (no signal).
      - Product 20002: quantity and price move in opposite directions across
        6 months -> should read as price-elastic.
      - Product 30003: sold in a single month -> not enough history for XYZ's
        own stats, must fall back to 'Z'; excluded from elasticity entirely.
      - Customer 101: 6 orders, one of which is a return (IsReturn=1) that
        must not count toward monetary/frequency.
      - Customer 103: exactly one order -> below RFM_MIN_TRANSACTIONS, must
        be excluded from RFM but still present in CLV.
    """
    months = pd.date_range("2023-01-01", periods=6, freq="MS")
    rows = []

    for i, m in enumerate(months):
        rows.append(dict(Invoice=f"A{100 + i}", StockCode="10001", Description_clean="Widget A",
                          Quantity=20, InvoiceDate=m + pd.DateOffset(days=2), Price=10.0,
                          CustomerID=101, Country="United Kingdom"))

    volatile_qty   = [5, 60, 8, 70, 4, 65]
    volatile_price = [20.0, 12.0, 21.0, 11.0, 22.0, 10.5]
    for i, m in enumerate(months):
        rows.append(dict(Invoice=f"B{100 + i}", StockCode="20002", Description_clean="Widget B",
                          Quantity=volatile_qty[i], InvoiceDate=m + pd.DateOffset(days=5),
                          Price=volatile_price[i], CustomerID=102, Country="United Kingdom"))

    rows.append(dict(Invoice="D300", StockCode="30003", Description_clean="Widget C",
                      Quantity=3, InvoiceDate=months[0] + pd.DateOffset(days=1), Price=50.0,
                      CustomerID=103, Country="France"))

    rows.append(dict(Invoice="C9001", StockCode="10001", Description_clean="Widget A",
                      Quantity=-2, InvoiceDate=months[1] + pd.DateOffset(days=3), Price=10.0,
                      CustomerID=101, Country="United Kingdom"))

    df = pd.DataFrame(rows)
    df["LineRevenue"] = df["Price"] * df["Quantity"]
    df["IsReturn"] = df["Invoice"].str.startswith("C").astype(int)
    df["IsService"] = 0
    df["HasCustomerID"] = df["CustomerID"].notna().astype(int)
    df["PriceIssue"] = (df["Price"] <= 0).astype(int)
    df = df.rename(columns={"CustomerID": "Customer ID"})
    return df


@pytest.fixture
def con():
    df = _build_transactions()
    c = duckdb.connect(":memory:")
    c.execute("CREATE TABLE transactions AS SELECT * FROM df")
    yield c
    c.close()
