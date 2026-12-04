-- ============================================
-- matched_promo_deductions.sql
-- ============================================
-- Question: Which promo_billback deductions match a planned
--           promotion, and what was the actual cost?
-- Tables:   promotions, deductions
-- Output:   promo_id, sku, retailer, actual_cost
-- Params:   None
-- Notes:    Matches deductions to promotions by retailer name
--           (p.retailer = d.retailer) and date window (14 days before promo
--           start through 90 days after promo end). A deduction
--           that fits several promotions is split across them in
--           proportion to planned cost (evenly if none has one),
--           so each dollar counts once. If actual
--           cost differs from planned cost, the promotion
--           over- or under-delivered on its budget.
-- ============================================

WITH charge_shares AS (
    SELECT
        p.promo_id, p.sku, p.retailer,
        COALESCE(
            d.amount * COALESCE(p.promo_cost, 0)
                / NULLIF(SUM(COALESCE(p.promo_cost, 0)) OVER (PARTITION BY d.deduction_id), 0),
            d.amount * 1.0 / COUNT(*) OVER (PARTITION BY d.deduction_id)
        ) AS share
    FROM promotions p
    JOIN deductions d
        ON p.retailer = d.retailer
       AND d.deduction_type = 'promo_billback'
       AND d.deduction_date BETWEEN date(p.start_week, '-14 days')
                                  AND date(p.end_week, '+90 days')
)
SELECT
    promo_id,
    sku,
    retailer,
    SUM(share) AS actual_cost
FROM charge_shares
GROUP BY promo_id, sku, retailer
ORDER BY actual_cost DESC;
