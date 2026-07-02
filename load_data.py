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
