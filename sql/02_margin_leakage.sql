-- Margin Leakage from Returns
-- Shows how much gross revenue each product loses to returns
-- Useful for identifying products that need quality/packaging improvements

WITH sales AS (
    SELECT
        StockCode,
        Description_clean,
        SUM(LineRevenue)  AS gross_revenue,
        SUM(Quantity)     AS units_sold
    FROM transactions
    WHERE IsReturn = 0 AND Price > 0
    GROUP BY StockCode, Description_clean
),
returns AS (
    SELECT
        StockCode,
        ABS(SUM(LineRevenue)) AS revenue_lost,
        ABS(SUM(Quantity))    AS units_returned
    FROM transactions
    WHERE IsReturn = 1
    GROUP BY StockCode
)
SELECT
    s.StockCode,
    s.Description_clean,
    ROUND(s.gross_revenue, 2)                                                         AS gross_revenue,
    ROUND(COALESCE(r.revenue_lost, 0), 2)                                             AS revenue_lost,
    ROUND(s.gross_revenue - COALESCE(r.revenue_lost, 0), 2)                          AS net_revenue,
    s.units_sold,
    COALESCE(r.units_returned, 0)                                                     AS units_returned,
    ROUND(100.0 * COALESCE(r.units_returned, 0) / NULLIF(s.units_sold, 0), 2)       AS return_rate_pct,
    ROUND(100.0 * COALESCE(r.revenue_lost, 0)   / NULLIF(s.gross_revenue, 0), 2)    AS leakage_pct
FROM sales s
LEFT JOIN returns r ON s.StockCode = r.StockCode
WHERE s.gross_revenue > 100
ORDER BY revenue_lost DESC;
