from pathlib import Path

# Paths
ROOT_DIR   = Path(__file__).parent
DB_PATH    = ROOT_DIR / "transactions.duckdb"
EXCEL_PATH = ROOT_DIR / "online_retail_II.xlsx"

# RFM
RFM_QUARTILES       = 4        # score customers 1–4
RFM_MIN_TRANSACTIONS = 2       # ignore customers with only 1 purchase

# Elasticity
ELASTICITY_MIN_MONTHS  = 3     # need at least 3 months of data per product
ELASTICITY_MIN_STDDEV  = 0.01  # price must have varied (not always same price)

# ABC-XYZ
ABC_A_THRESHOLD = 0.80   # top 80% of revenue = A products
ABC_B_THRESHOLD = 0.95   # next 15% = B products, rest = C
XYZ_X_THRESHOLD = 0.50   # CV below 0.5 = stable demand
XYZ_Y_THRESHOLD = 1.00   # CV below 1.0 = variable, above = unpredictable

# Cohort
COHORT_MIN_CUSTOMERS   = 10    # ignore cohorts smaller than this
COHORT_MAX_MONTHS      = 12    # how many months forward to track

# Forecasting
FORECAST_PERIODS = 90          # days to forecast forward

# CLV tiers (percentile cutoffs)
CLV_TOP_TIER = 0.90    # top 10%
CLV_MID_TIER = 0.50    # next 40%, bottom 50% is the rest
