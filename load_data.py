"""
ETL: Excel → DuckDB
--------------------
Reads both sheets of the Online Retail II Excel file (~115 MB, 1M+ rows),
concatenates them, enforces column types, and writes a single `transactions`
table to a local DuckDB file (transactions.duckdb).

Run this script once before starting the API server.
Expected runtime: ~2 minutes on a standard laptop.

Derived columns added during ingestion (expected to already exist in the file):
  LineRevenue  : Price × Quantity (for each line item)
  IsReturn     : 1 if Invoice starts with "C" (credit note)
  IsService    : 1 if StockCode is non-product (POSTAGE, DOT, MANUAL, etc.)
  HasCustomerID: 1 if Customer ID is not null
  PriceIssue   : 1 if Price <= 0
  Description_clean : Description stripped of leading/trailing whitespace
"""

import pandas as pd
import duckdb
from pathlib import Path

EXCEL_PATH = Path(__file__).parent / "online_retail_II.xlsx"
DB_PATH = Path(__file__).parent / "transactions.duckdb"


def load():
    print("Loading Excel sheets (this takes ~2 min for 1M rows)...")

    df1 = pd.read_excel(EXCEL_PATH, sheet_name="Year 2009-2010")
    print(f"  Sheet 1: {len(df1):,} rows")

    df2 = pd.read_excel(EXCEL_PATH, sheet_name="Year 2010-2011")
    print(f"  Sheet 2: {len(df2):,} rows")

    df = pd.concat([df1, df2], ignore_index=True)
    print(f"  Combined: {len(df):,} rows")

    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
    df["LineRevenue"] = pd.to_numeric(df["LineRevenue"], errors="coerce")
    df["IsReturn"] = df["IsReturn"].fillna(0).astype(int)
    df["IsService"] = df["IsService"].fillna(0).astype(int)
    df["HasCustomerID"] = df["HasCustomerID"].fillna(0).astype(int)
    df["PriceIssue"] = df["PriceIssue"].fillna(0).astype(int)

    print(f"Writing to {DB_PATH}...")
    con = duckdb.connect(str(DB_PATH))
    con.execute("DROP TABLE IF EXISTS transactions")
    con.execute("CREATE TABLE transactions AS SELECT * FROM df")
    count = con.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    con.close()
    print(f"Done! {count:,} rows in transactions.duckdb")


if __name__ == "__main__":
    load()
