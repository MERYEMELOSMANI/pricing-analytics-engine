import pandas as pd
from prophet import Prophet
from config import FORECAST_PERIODS


def compute_forecast(con, country: str) -> dict:
    sql = f"""
    SELECT
        DATE_TRUNC('month', InvoiceDate)::DATE AS ds,
        ROUND(SUM(LineRevenue), 2)             AS y
    FROM transactions
    WHERE IsReturn = 0
      AND Price > 0
      AND Quantity > 0
      AND Country = '{country}'
    GROUP BY DATE_TRUNC('month', InvoiceDate)::DATE
    ORDER BY ds
    """

    history = con.execute(sql).df()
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
