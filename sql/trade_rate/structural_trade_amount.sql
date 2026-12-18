-- ============================================
-- structural_trade_amount.sql
-- ============================================
-- Question: What is the total structural (planned) trade spend
--           in dollars, broken out by retailer?
-- Tables:   scan_data, stores, sku_costs
-- Output:   retailer, channel_revenue, trade_rate, structural_trade_dollars
-- Params:   :oldest_week — the 52nd-most-recent distinct
--           week_ending from trailing_52_weeks.sql
-- Notes:    Gap query — this calculation was done in Python by
--           pairing revenue_by_retailer results with channel
--           trade rates. This query does it in pure SQL.
--           Locked number (workbook): structural trade =
--           $3,177,051 (9.8% of revenue). Same channel mapping
--           as the workbook, so both return the same total.
--           Channel mapping: National mass retailer, Club retailer, Natural grocer, Regional natural grocer,
--           Conventional grocer, Distributor A, DTC, Distributor B each have their own rate column;
--           all other retailers use trade_spend_pct_regional.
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
)
SELECT
    cr.retailer,
    cr.revenue AS channel_revenue,
    CASE cr.retailer
        WHEN 'National mass retailer'     THEN rates.rate_mass
        WHEN 'Club retailer'      THEN rates.rate_club
        WHEN 'Natural grocer' THEN rates.rate_natural
        WHEN 'Regional natural grocer'     THEN rates.rate_regnatural
        WHEN 'Conventional grocer'      THEN rates.rate_conventional
        WHEN 'Distributor A'        THEN rates.rate_distributor_a
        WHEN 'DTC'         THEN rates.rate_dtc
        WHEN 'Distributor B'        THEN rates.rate_distributor_b
        ELSE rates.rate_regional
    END AS trade_rate,
    cr.revenue * CASE cr.retailer
        WHEN 'National mass retailer'     THEN rates.rate_mass
        WHEN 'Club retailer'      THEN rates.rate_club
        WHEN 'Natural grocer' THEN rates.rate_natural
        WHEN 'Regional natural grocer'     THEN rates.rate_regnatural
        WHEN 'Conventional grocer'      THEN rates.rate_conventional
        WHEN 'Distributor A'        THEN rates.rate_distributor_a
        WHEN 'DTC'         THEN rates.rate_dtc
        WHEN 'Distributor B'        THEN rates.rate_distributor_b
        ELSE rates.rate_regional
    END AS structural_trade_dollars
FROM channel_revenue cr
CROSS JOIN channel_rates rates
ORDER BY cr.revenue DESC;
