-- ============================================
-- all_in_trade_rate.sql
-- ============================================
-- Question: What is the all-in trade rate (structural +
--           operational waste) as a percentage of revenue?
-- Tables:   scan_data, stores, sku_costs, deductions
-- Output:   total_revenue, structural_trade, operational_waste,
--           all_in_trade, structural_rate, waste_rate, all_in_rate
-- Params:   :oldest_week — 52nd-most-recent distinct week_ending
--           :max_scan — most recent week_ending (for deduction
--           trailing-365 window)
-- Notes:    Gap query — was Python arithmetic combining three
--           separate query results. Locked numbers: revenue
--           $32,323,140, structural $3,177,051 (9.8%), waste
--           $343,281 (1.1%), all-in 10.9%. The structural CTE uses
--           the workbook's channel mapping, so the two agree.
-- ============================================

WITH revenue AS (
    SELECT SUM(dollars_sold) AS total
    FROM scan_data
    WHERE week_ending >= :oldest_week
),
channel_revenue AS (
    SELECT s.retailer,
           SUM(sd.dollars_sold) AS rev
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
structural AS (
    SELECT SUM(
        cr.rev * CASE cr.retailer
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
    ) AS total
    FROM channel_revenue cr
    CROSS JOIN channel_rates rates
),
waste AS (
    SELECT SUM(amount) AS total
    FROM deductions
    WHERE deduction_date > date(:max_scan, '-365 days')
      AND deduction_date <= :max_scan
      AND deduction_type != 'promo_billback'
)
SELECT
    r.total                               AS total_revenue,
    s.total                               AS structural_trade,
    w.total                               AS operational_waste,
    s.total + w.total                      AS all_in_trade,
    ROUND(s.total * 100.0 / r.total, 1)   AS structural_rate_pct,
    ROUND(w.total * 100.0 / r.total, 1)   AS waste_rate_pct,
    ROUND((s.total + w.total) * 100.0 / r.total, 1) AS all_in_rate_pct
FROM revenue r, structural s, waste w;
