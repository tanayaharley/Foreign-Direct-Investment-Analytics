-- Sectors with a persistently low FDI-to-GDP ratio, 2000-01 to 2016-17.
-- "Structurally under-invested" = below that year's median sector in at least 80% of
-- years, ranked by lowest average ratio. Catch-all rows are excluded.
WITH ratios AS (
    SELECT f.sector, f.year, f.fdi_usd_million, 1e6 * f.fdi_usd_million / g.gdp_usd AS fdi_to_gdp
    FROM fdi f JOIN gdp g ON g.year = f.year
    WHERE f.sector NOT LIKE 'MISCELLANEOUS%'
),
ranked AS (
    SELECT *, PERCENT_RANK() OVER (PARTITION BY year ORDER BY fdi_to_gdp) AS pct FROM ratios
)
SELECT sector,
       SUM(fdi_usd_million)                       AS total_fdi_usd_million,
       AVG(fdi_to_gdp) * 1e6                      AS avg_fdi_per_million_gdp,
       AVG(CASE WHEN pct < 0.5 THEN 1.0 ELSE 0 END) AS share_years_below_median,
       SUM(CASE WHEN fdi_usd_million = 0 THEN 1 ELSE 0 END) AS years_with_zero_fdi
FROM ranked
GROUP BY sector
HAVING share_years_below_median >= 0.8
ORDER BY avg_fdi_per_million_gdp
LIMIT 8;
