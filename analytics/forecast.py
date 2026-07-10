"""
Revenue Forecasting
-------------------
Forecasts monthly revenue for a given country using Facebook Prophet.

Model configuration:
  - yearly_seasonality = True   : captures Q4 gift-retail peak
  - weekly_seasonality = False  : monthly data has no weekly signal
  - daily_seasonality  = False  : same reason
  - seasonality_mode   = "multiplicative"
      Revenue scales with the base level — a 30% Q4 uplift on £1M is different
      from a 30% uplift on £100k. Multiplicative mode handles this correctly.

Training data: all historical monthly revenue for the selected country.
Forecast horizon: 3 months ahead (periods=3, freq="MS" = month start).

Returns both the historical series and the forecast with confidence intervals
(yhat_lower / yhat_upper), which are rendered as a shaded band in the dashboard.
"""

import pandas as pd
from prophet import Prophet
from config import FORECAST_PERIODS


def compute_forecast(con, country: str) -> dict:
    """
    Fit Prophet on historical monthly revenue and forecast 3 months ahead.

    Parameters
    ----------
    con     : duckdb.DuckDBPyConnection
    country : str — e.g. "United Kingdom"

    Returns
    -------
    dict with keys:
        "history"  : DataFrame(date, revenue)
        "forecast" : DataFrame(date, forecast, lower_bound, upper_bound)
    """
    sql = """
    SELECT
        DATE_TRUNC('month', InvoiceDate)::DATE AS ds,
        ROUND(SUM(LineRevenue), 2)             AS y
    FROM transactions
    WHERE IsReturn = 0
      AND Price > 0
      AND Quantity > 0
      AND Country = ?
    GROUP BY DATE_TRUNC('month', InvoiceDate)::DATE
    ORDER BY ds
    """

    history = con.execute(sql, [country]).df()

    if len(history) < 2:
        raise ValueError(f"Not enough monthly history to forecast for '{country}' ({len(history)} month(s) of data)")

    history["ds"] = pd.to_datetime(history["ds"])

    model = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=False,
        daily_seasonality=False,
        seasonality_mode="multiplicative",
    )
    model.fit(history)

    future = model.make_future_dataframe(periods=3, freq="MS")
    forecast = model.predict(future)

    forecast_out = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].copy()
    forecast_out.columns = ["date", "forecast", "lower_bound", "upper_bound"]
    forecast_out[["forecast", "lower_bound", "upper_bound"]] = (
        forecast_out[["forecast", "lower_bound", "upper_bound"]].round(2)
    )

    return {
        "history": history.rename(columns={"ds": "date", "y": "revenue"}),
        "forecast": forecast_out,
    }
