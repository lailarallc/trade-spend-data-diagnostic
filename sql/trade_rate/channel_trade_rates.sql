-- ============================================
-- channel_trade_rates.sql
-- ============================================
-- Question: What is the average structural trade rate for each
--           sales channel?
-- Tables:   sku_costs
-- Output:   One row with avg trade rate per channel (9 columns)
-- Params:   None
-- Notes:    Cleaned from workbook code that ran 6 separate queries
--           via Python f-string interpolation. This single query
--           returns all channels at once. Rates are the negotiated
--           rate-card discounts embedded in wholesale pricing.
-- ============================================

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
FROM sku_costs;
