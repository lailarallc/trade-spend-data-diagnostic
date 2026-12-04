-- ============================================
-- promo_performance.sql
-- ============================================
-- Question: What is the ROI of each promotion based on
--           pre/during volume comparison?
-- Tables:   promotions, scan_data, stores, deductions
-- Output:   promo_id, sku, retailer, promo_type, start_week,
--           end_week, planned_cost, actual_cost, baseline_avg,
--           during_avg, incremental_volume, asp, incremental_revenue,
--           roi, cost_source
-- Params:   :window — number of weeks for pre-period baseline
--           (default 4, range 1–12)
-- Notes:    Same method and weeks as the workbook (Tab 3), so the
--           two return the same ROI for every promotion:
--           - Start and end snap to the nearest scan week (a tie
--             goes to the later week). Weeks are counted from the
--             list of distinct scan weeks; a missing week counts
--             as 0 units.
--           - Baseline: average of the :window weeks before start.
--           - During: average of the first duration_weeks weeks
--             (at most 12) from start, not past end.
--           - Only promotions with POS data get an ROI: units in the
--             during weeks, plus units 9-12 weeks before start or
--             1-4 weeks after end. Same test as the workbook.
--           - ASP is rounded to the cent before use.
--           - Cost is actual (split by planned cost, see
--             matched_promo_deductions.sql), else planned.
--           Does not adjust for seasonality, does not model
--           pantry-loading, not a causal model.
-- ============================================

WITH weeks AS (
    SELECT week_ending, ROW_NUMBER() OVER (ORDER BY week_ending) AS idx
    FROM (SELECT DISTINCT week_ending FROM scan_data)
),
weekly_vol AS MATERIALIZED (
    SELECT sd.sku, s.retailer, sd.week_ending, SUM(sd.units_sold) AS units
    FROM scan_data sd
    JOIN stores s ON sd.store_id = s.store_id
    GROUP BY sd.sku, s.retailer, sd.week_ending
),
asp AS (
    SELECT
        sd.sku,
        s.retailer,
        AVG(sd.dollars_sold * 1.0 / sd.units_sold) AS avg_price
    FROM scan_data sd
    JOIN stores s ON sd.store_id = s.store_id
    WHERE sd.units_sold > 0
    GROUP BY sd.sku, s.retailer
),
charge_shares AS (
    -- Split each deduction across matching promos by planned cost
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
),
actual_costs AS (
    SELECT promo_id, sku, retailer, SUM(share) AS actual_cost
    FROM charge_shares
    GROUP BY promo_id, sku, retailer
),
nearest AS (
    -- Snap start and end to the nearest scan week; a tie goes to the later week
    SELECT
        p.promo_id,
        w.idx,
        ROW_NUMBER() OVER (PARTITION BY p.promo_id
            ORDER BY ABS(julianday(w.week_ending) - julianday(p.start_week)), w.idx DESC) AS start_rank,
        ROW_NUMBER() OVER (PARTITION BY p.promo_id
            ORDER BY ABS(julianday(w.week_ending) - julianday(p.end_week)), w.idx DESC) AS end_rank
    FROM promotions p
    CROSS JOIN weeks w
),
promo_weeks AS (
    SELECT
        p.*,
        COALESCE(p.duration_weeks, 0) AS dur,
        s.idx AS start_idx,
        e.idx AS end_idx
    FROM promotions p
    JOIN nearest s ON s.promo_id = p.promo_id AND s.start_rank = 1
    JOIN nearest e ON e.promo_id = p.promo_id AND e.end_rank = 1
),
promo_vol AS (
    -- One row per promo per scan week near it; missing weeks count as 0 units
    SELECT pw.promo_id, w.idx - pw.start_idx AS from_start, w.idx - pw.end_idx AS from_end,
           COALESCE(wv.units, 0) AS units
    FROM promo_weeks pw
    JOIN weeks w ON w.idx BETWEEN pw.start_idx - 12 AND MAX(pw.end_idx, pw.start_idx) + 12
    LEFT JOIN weekly_vol wv ON wv.sku = pw.sku AND wv.retailer = pw.retailer
                         AND wv.week_ending = w.week_ending
),
volumes AS (
    SELECT
        pw.promo_id,
        AVG(CASE WHEN pv.from_start BETWEEN -:window AND -1 THEN pv.units END) AS baseline_avg,
        AVG(CASE WHEN pv.from_start >= 0
                  AND pv.from_start < MIN(CASE WHEN pw.dur > 0 THEN pw.dur ELSE 1 END, 12)
                  AND pv.from_end <= 0 THEN pv.units END) AS during_avg,
        MAX(CASE WHEN pv.from_start >= 0 AND pv.from_end <= 0 AND pv.units > 0 THEN 1 ELSE 0 END) AS has_during,
        MAX(CASE WHEN pv.from_start BETWEEN -12 AND -9 AND pv.units > 0 THEN 1 ELSE 0 END) AS has_pre,
        MAX(CASE WHEN pv.from_end BETWEEN 1 AND 4 AND pv.units > 0 THEN 1 ELSE 0 END) AS has_post
    FROM promo_weeks pw
    JOIN promo_vol pv ON pv.promo_id = pw.promo_id
    GROUP BY pw.promo_id
),
results AS (
    SELECT
        pw.promo_id, pw.sku, pw.retailer, pw.promo_type, pw.start_week, pw.end_week,
        pw.promo_cost AS planned_cost,
        ac.actual_cost,
        v.baseline_avg,
        v.during_avg,
        (v.during_avg - v.baseline_avg) * (CASE WHEN pw.dur > 0 THEN pw.dur ELSE 1 END) AS incremental_volume,
        ROUND(a.avg_price, 2) AS asp,
        CASE WHEN ac.actual_cost THEN ac.actual_cost ELSE pw.promo_cost END AS cost
    FROM promo_weeks pw
    JOIN volumes v ON v.promo_id = pw.promo_id
    LEFT JOIN asp a ON a.sku = pw.sku AND a.retailer = pw.retailer
    LEFT JOIN actual_costs ac ON ac.promo_id = pw.promo_id AND ac.sku = pw.sku AND ac.retailer = pw.retailer
    WHERE v.has_during = 1 AND (v.has_pre = 1 OR v.has_post = 1)
      AND a.avg_price
)
SELECT
    promo_id,
    sku,
    retailer,
    promo_type,
    start_week,
    end_week,
    planned_cost,
    actual_cost,
    ROUND(baseline_avg, 1)                   AS baseline_avg,
    ROUND(during_avg, 1)                     AS during_avg,
    ROUND(incremental_volume, 1)             AS incremental_volume,
    asp,
    ROUND(incremental_volume * asp, 2)       AS incremental_revenue,
    incremental_volume * asp / NULLIF(cost, 0) AS roi,
    CASE WHEN actual_cost THEN 'actual' ELSE 'planned' END AS cost_source
FROM results
WHERE incremental_volume IS NOT NULL
  AND NULLIF(cost, 0) IS NOT NULL
ORDER BY roi DESC;
-- To change the pre-period window, replace :window with an
-- integer 1–12 (e.g., 4 for a 4-week baseline).
