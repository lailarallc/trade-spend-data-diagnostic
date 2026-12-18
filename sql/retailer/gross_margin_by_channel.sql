-- ============================================
-- gross_margin_by_channel.sql
-- ============================================
-- Question: What is the average gross margin for each sales
--           channel based on COGS and wholesale pricing?
-- Tables:   sku_costs
-- Output:   channel, avg_cogs, avg_wholesale, gross_margin_pct
-- Params:   None
-- Notes:    Cleaned from workbook code that ran 6 separate
--           queries via Python f-string interpolation. This
--           single query returns all channels. Gross margin =
--           (wholesale - COGS) / wholesale.
-- ============================================

SELECT
    'National mass retailer' AS channel,
    AVG(cogs_per_unit) AS avg_cogs,
    AVG(wholesale_mass) AS avg_wholesale,
    ROUND((AVG(wholesale_mass) - AVG(cogs_per_unit)) * 100.0
          / AVG(wholesale_mass), 1) AS gross_margin_pct
FROM sku_costs
UNION ALL
SELECT 'Club retailer',
    AVG(cogs_per_unit), AVG(wholesale_club),
    ROUND((AVG(wholesale_club) - AVG(cogs_per_unit)) * 100.0
          / AVG(wholesale_club), 1)
FROM sku_costs
UNION ALL
SELECT 'Natural grocer',
    AVG(cogs_per_unit), AVG(wholesale_natural),
    ROUND((AVG(wholesale_natural) - AVG(cogs_per_unit)) * 100.0
          / AVG(wholesale_natural), 1)
FROM sku_costs
UNION ALL
SELECT 'Regional natural grocer',
    AVG(cogs_per_unit), AVG(wholesale_regnatural),
    ROUND((AVG(wholesale_regnatural) - AVG(cogs_per_unit)) * 100.0
          / AVG(wholesale_regnatural), 1)
FROM sku_costs
UNION ALL
SELECT 'Distributor A',
    AVG(cogs_per_unit), AVG(wholesale_distributor_a),
    ROUND((AVG(wholesale_distributor_a) - AVG(cogs_per_unit)) * 100.0
          / AVG(wholesale_distributor_a), 1)
FROM sku_costs
UNION ALL
SELECT 'Distributor B',
    AVG(cogs_per_unit), AVG(wholesale_distributor_b),
    ROUND((AVG(wholesale_distributor_b) - AVG(cogs_per_unit)) * 100.0
          / AVG(wholesale_distributor_b), 1)
FROM sku_costs
UNION ALL
SELECT 'DTC',
    AVG(cogs_per_unit), AVG(wholesale_dtc),
    ROUND((AVG(wholesale_dtc) - AVG(cogs_per_unit)) * 100.0
          / AVG(wholesale_dtc), 1)
FROM sku_costs
UNION ALL
SELECT 'Regional',
    AVG(cogs_per_unit), AVG(wholesale_regional),
    ROUND((AVG(wholesale_regional) - AVG(cogs_per_unit)) * 100.0
          / AVG(wholesale_regional), 1)
FROM sku_costs;
