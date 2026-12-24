import sqlite3
import pandas as pd

QUERY = """
WITH sales_enriched AS (
    SELECT
        s.country,
        s.total_amount,
        c.region,
        c.population,
        ROUND(s.total_amount * 1.0 / NULLIF(c.population, 0), 6) AS sales_per_capita
    FROM sales_summary s
    LEFT JOIN country_metrics c
        ON s.country = c.country
)
SELECT
    country,
    region,
    total_amount,
    sales_per_capita,
    RANK() OVER (ORDER BY total_amount DESC) AS revenue_rank,
    SUM(total_amount) OVER () AS grand_total,
    ROUND(total_amount * 100.0 / SUM(total_amount) OVER (), 2) AS share_pct
FROM sales_enriched
ORDER BY revenue_rank;
"""

conn = sqlite3.connect("data/sales.db")
try:
    result = pd.read_sql(QUERY, conn)
    print(result.to_string(index=False))
finally:
    conn.close()