-- ============================================
-- net_net_margin.sql
-- ============================================
-- Question: What is each retailer's net-net effective margin
--           after all trade costs?
-- Tables:   scan_data, stores, sku_costs, deductions, retailers
-- Output:   retailer, revenue, gross_margin_pct, structural_rate,
--           after_structural_pct, op_ded_rate, pb_ded_rate,
--           net_net_margin_pct
-- Params:   :oldest_week — 52nd-most-recent distinct week_ending
--           :max_scan — most recent week_ending
-- Notes:    Gap query — the workbook computed this in Python by
--           combining 4 separate queries. Margin waterfall:
--           gross margin -> minus structural trade rate -> minus
--           op deductions / revenue = net-net. Promo billback is
--           shown but not subtracted (canon: all-in excludes it).
--           Excludes freight, warehousing, and non-trade SG&A.
-- ============================================

WITH channel_revenue AS (
    SELECT s.retailer,
           SUM(sd.dollars_sold) AS revenue
    FROM scan_data sd
    JOIN stores s ON sd.store_id = s.store_id
    WHERE sd.week_ending >= :oldest_week
    GROUP BY s.retailer
),
channel_rates AS (
    SELECT
        AVG(trade_spend_pct_mass)     AS rate_mass,
        AVG(trade_spend_pct_club)      AS rate_club,
        AVG(trade_spend_pct_natural) AS rate_natural,
        AVG(trade_spend_pct_regnatural)     AS rate_regnatural,
        AVG(trade_spend_pct_conventional)      AS rate_conventional,
        AVG(trade_spend_pct_distributor_a)        AS rate_distributor_a,
        AVG(trade_spend_pct_dtc)         AS rate_dtc,
        AVG(trade_spend_pct_distributor_b)        AS rate_distributor_b,
        AVG(trade_spend_pct_regional)    AS rate_regional
    FROM sku_costs
),
gross_margins AS (
    SELECT 'National mass retailer' AS channel,
        (AVG(wholesale_mass) - AVG(cogs_per_unit)) / AVG(wholesale_mass) AS gm
    FROM sku_costs
    UNION ALL SELECT 'Club retailer',
        (AVG(wholesale_club) - AVG(cogs_per_unit)) / AVG(wholesale_club) FROM sku_costs
    UNION ALL SELECT 'Natural grocer',
        (AVG(wholesale_natural) - AVG(cogs_per_unit)) / AVG(wholesale_natural) FROM sku_costs
    UNION ALL SELECT 'Regional natural grocer',
        (AVG(wholesale_regnatural) - AVG(cogs_per_unit)) / AVG(wholesale_regnatural) FROM sku_costs
    UNION ALL SELECT 'Distributor A',
        (AVG(wholesale_distributor_a) - AVG(cogs_per_unit)) / AVG(wholesale_distributor_a) FROM sku_costs
    UNION ALL SELECT 'DTC',
        (AVG(wholesale_dtc) - AVG(cogs_per_unit)) / AVG(wholesale_dtc) FROM sku_costs
    UNION ALL SELECT 'Distributor B',
        (AVG(wholesale_distributor_b) - AVG(cogs_per_unit)) / AVG(wholesale_distributor_b) FROM sku_costs
    UNION ALL SELECT 'Regional',
        (AVG(wholesale_regional) - AVG(cogs_per_unit)) / AVG(wholesale_regional) FROM sku_costs
),
op_deductions AS (
    SELECT r.name AS retailer, SUM(d.amount) AS total
    FROM deductions d
    JOIN retailers r ON r.retailer_id = d.retailer_id
    WHERE d.deduction_date > date(:max_scan, '-365 days')
      AND d.deduction_date <= :max_scan
      AND d.deduction_type != 'promo_billback'
    GROUP BY r.name
),
pb_deductions AS (
    SELECT r.name AS retailer, SUM(d.amount) AS total
    FROM deductions d
    JOIN retailers r ON r.retailer_id = d.retailer_id
    WHERE d.deduction_date > date(:max_scan, '-365 days')
      AND d.deduction_date <= :max_scan
      AND d.deduction_type = 'promo_billback'
    GROUP BY r.name
)
SELECT
    cr.retailer,
    cr.revenue,
    ROUND(gm.gm * 100, 1) AS gross_margin_pct,
    ROUND(CASE cr.retailer
        WHEN 'National mass retailer'     THEN rates.rate_mass
        WHEN 'Club retailer'      THEN rates.rate_club
        WHEN 'Natural grocer' THEN rates.rate_natural
        WHEN 'Regional natural grocer'     THEN rates.rate_regnatural
        WHEN 'Conventional grocer'      THEN rates.rate_conventional
        WHEN 'Distributor A'        THEN rates.rate_distributor_a
        WHEN 'DTC'         THEN rates.rate_dtc
        WHEN 'Distributor B'        THEN rates.rate_distributor_b
        ELSE rates.rate_regional
    END * 100, 1) AS structural_rate_pct,
    ROUND((gm.gm - CASE cr.retailer
        WHEN 'National mass retailer'     THEN rates.rate_mass
        WHEN 'Club retailer'      THEN rates.rate_club
        WHEN 'Natural grocer' THEN rates.rate_natural
        WHEN 'Regional natural grocer'     THEN rates.rate_regnatural
        WHEN 'Conventional grocer'      THEN rates.rate_conventional
        WHEN 'Distributor A'        THEN rates.rate_distributor_a
        WHEN 'DTC'         THEN rates.rate_dtc
        WHEN 'Distributor B'        THEN rates.rate_distributor_b
        ELSE rates.rate_regional
    END) * 100, 1) AS after_structural_pct,
    ROUND(COALESCE(od.total, 0) * 100.0 / cr.revenue, 1) AS op_ded_rate_pct,
    ROUND(COALESCE(pb.total, 0) * 100.0 / cr.revenue, 1) AS pb_ded_rate_pct,
    ROUND((gm.gm
        - CASE cr.retailer
            WHEN 'National mass retailer'     THEN rates.rate_mass
            WHEN 'Club retailer'      THEN rates.rate_club
            WHEN 'Natural grocer' THEN rates.rate_natural
            WHEN 'Regional natural grocer'     THEN rates.rate_regnatural
            WHEN 'Conventional grocer'      THEN rates.rate_conventional
            WHEN 'Distributor A'        THEN rates.rate_distributor_a
            WHEN 'DTC'         THEN rates.rate_dtc
            WHEN 'Distributor B'        THEN rates.rate_distributor_b
            ELSE rates.rate_regional
          END
        - COALESCE(od.total, 0) / cr.revenue
    ) * 100, 1) AS net_net_margin_pct
FROM channel_revenue cr
CROSS JOIN channel_rates rates
LEFT JOIN gross_margins gm
    ON gm.channel = CASE
        WHEN cr.retailer IN ('National mass retailer','Club retailer','Natural grocer','Regional natural grocer','Distributor A','DTC','Distributor B')
        THEN cr.retailer ELSE 'Regional' END
LEFT JOIN op_deductions od
    ON od.retailer = cr.retailer
LEFT JOIN pb_deductions pb
    ON pb.retailer = cr.retailer
ORDER BY cr.revenue DESC;
