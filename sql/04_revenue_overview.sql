-- Monthly Revenue Overview with MoM Growth
-- Uses LAG() window function to compute month-over-month growth per country
-- Also includes customer count to track engagement alongside revenue

WITH monthly_revenue AS (
    SELECT
        DATE_TRUNC('month', InvoiceDate)::DATE   AS month,
        Country,
        COUNT(DISTINCT Invoice)                  AS orders,
        COUNT(DISTINCT "Customer ID")            AS customers,
        SUM(LineRevenue)                         AS revenue
    FROM transactions
    WHERE IsReturn = 0 AND Price > 0 AND Quantity > 0
    GROUP BY DATE_TRUNC('month', InvoiceDate)::DATE, Country
)
SELECT
    month,
    Country,
    orders,
    customers,
    ROUND(revenue, 2) AS revenue,
    ROUND(
        100.0 * (revenue - LAG(revenue) OVER (PARTITION BY Country ORDER BY month))
              / NULLIF(LAG(revenue) OVER (PARTITION BY Country ORDER BY month), 0),
        1
    ) AS mom_growth_pct
FROM monthly_revenue
ORDER BY month, revenue DESC;
