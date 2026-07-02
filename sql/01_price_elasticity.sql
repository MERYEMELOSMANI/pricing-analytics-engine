-- Price Elasticity by Product
-- Measures correlation between avg monthly price and quantity sold
-- Negative score = elastic (price up → demand down)
-- Positive score = inelastic/premium (price up → demand unaffected or rises)

WITH monthly_stats AS (
    SELECT
        StockCode,
        Description_clean,
        DATE_TRUNC('month', InvoiceDate) AS month,
        AVG(Price)      AS avg_price,
        SUM(Quantity)   AS total_qty
    FROM transactions
    WHERE IsReturn = 0
      AND PriceIssue = 0
      AND Price > 0
      AND Quantity > 0
    GROUP BY StockCode, Description_clean, DATE_TRUNC('month', InvoiceDate)
)
SELECT
    StockCode,
    Description_clean,
    ROUND(CORR(avg_price, total_qty), 3)   AS elasticity_score,
    ROUND(AVG(avg_price), 2)               AS avg_price,
    ROUND(AVG(total_qty), 1)               AS avg_monthly_qty,
    COUNT(*)                               AS months_observed,
    CASE
        WHEN CORR(avg_price, total_qty) < -0.5 THEN 'High Elasticity'
        WHEN CORR(avg_price, total_qty) < 0    THEN 'Moderate Elasticity'
        ELSE 'Inelastic / Premium'
    END AS elasticity_label
FROM monthly_stats
GROUP BY StockCode, Description_clean
HAVING COUNT(*) >= 3
ORDER BY ABS(CORR(avg_price, total_qty)) DESC;
