-- ============================================
-- MONITORING QUERIES для trading_state_ultimate.db
-- Периодический мониторинг ключевых метрик
-- ============================================

-- 1. ОБЩАЯ СТАТИСТИКА (ежедневно)
SELECT
    COUNT(*) as total_closed_trades,
    COUNT(DISTINCT portfolio_id) as active_portfolios,
    SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as total_wins,
    ROUND(SUM(pnl), 2) as total_pnl,
    ROUND(AVG(pnl), 2) as avg_pnl,
    ROUND(SUM(CASE WHEN pnl > 0 THEN pnl END), 2) as gross_profit,
    ROUND(SUM(CASE WHEN pnl < 0 THEN pnl END), 2) as gross_loss,
    ROUND(AVG(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) * 100, 2) as overall_win_rate
FROM trades_history
WHERE status = 'CLOSED';

-- 2. ТОП-10 ПОРТФЕЛЕЙ ПО ПРИБЫЛИ (еженедельно)
SELECT
    portfolio_id,
    COUNT(*) as trades,
    ROUND(AVG(pnl), 2) as avg_pnl,
    ROUND(SUM(pnl), 2) as total_pnl,
    ROUND(SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as win_rate,
    ROUND(AVG(CASE WHEN pnl > 0 THEN pnl END), 2) as avg_win,
    ROUND(AVG(CASE WHEN pnl < 0 THEN pnl END), 2) as avg_loss
FROM trades_history
WHERE status = 'CLOSED'
GROUP BY portfolio_id
ORDER BY total_pnl DESC
LIMIT 10;

-- 3. ХУДШИЕ ПОРТФЕЛИ (еженедельно)
SELECT
    portfolio_id,
    COUNT(*) as trades,
    ROUND(SUM(pnl), 2) as total_pnl,
    ROUND(SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as win_rate,
    MIN(pnl) as worst_trade,
    ROUND(AVG(CASE WHEN pnl < 0 THEN pnl END), 2) as avg_loss
FROM trades_history
WHERE status = 'CLOSED'
GROUP BY portfolio_id
ORDER BY total_pnl ASC
LIMIT 10;

-- 4. МОНИТОРИНГ СЕРИЙ ПОРАЖЕНИЙ (ежедневно)
WITH recent_trades AS (
    SELECT
        portfolio_id,
        trade_id,
        pnl,
        entry_time,
        CASE WHEN pnl > 0 THEN 1 ELSE 0 END as is_win,
        LAG(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) OVER (PARTITION BY portfolio_id ORDER BY entry_time) as prev_is_win
    FROM trades_history
    WHERE status = 'CLOSED'
    ORDER BY portfolio_id, entry_time DESC
),
current_streaks AS (
    SELECT
        portfolio_id,
        is_win,
        SUM(CASE
            WHEN prev_is_win = is_win OR prev_is_win IS NULL THEN 0
            ELSE 1
        END) OVER (PARTITION BY portfolio_id ORDER BY entry_time DESC) as streak_group
    FROM recent_trades
)
SELECT
    portfolio_id,
    is_win,
    COUNT(*) as current_streak_length,
    ROUND(AVG(pnl), 2) as avg_pnl_in_streak
FROM current_streaks
WHERE streak_group = 0 AND is_win = 0  -- Текущая серия поражений
GROUP BY portfolio_id, is_win
HAVING current_streak_length >= 2
ORDER BY current_streak_length DESC;

-- 5. MOMENTUM ANALYSIS (еженедельно)
WITH trade_sequence AS (
    SELECT
        portfolio_id,
        pnl,
        CASE WHEN pnl > 0 THEN 1 ELSE 0 END as is_win,
        LAG(CASE WHEN pnl > 0 THEN 1 ELSE 0 END, 1) OVER (PARTITION BY portfolio_id ORDER BY entry_time) as prev1,
        LAG(CASE WHEN pnl > 0 THEN 1 ELSE 0 END, 2) OVER (PARTITION BY portfolio_id ORDER BY entry_time) as prev2,
        LAG(CASE WHEN pnl > 0 THEN 1 ELSE 0 END, 3) OVER (PARTITION BY portfolio_id ORDER BY entry_time) as prev3
    FROM trades_history
    WHERE status = 'CLOSED'
),
momentum_context AS (
    SELECT
        portfolio_id,
        is_win,
        pnl,
        CASE
            WHEN prev1 = 1 AND prev2 = 1 AND prev3 = 1 THEN 'After 3 wins'
            WHEN prev1 = 1 AND prev2 = 1 THEN 'After 2 wins'
            WHEN prev1 = 1 THEN 'After 1 win'
            WHEN prev1 = 0 AND prev2 = 0 AND prev3 = 0 THEN 'After 3 losses'
            WHEN prev1 = 0 AND prev2 = 0 THEN 'After 2 losses'
            WHEN prev1 = 0 THEN 'After 1 loss'
            ELSE 'First trade'
        END as context
    FROM trade_sequence
    WHERE prev1 IS NOT NULL
)
SELECT
    context,
    COUNT(*) as trade_count,
    ROUND(SUM(CASE WHEN is_win = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as win_rate,
    ROUND(AVG(pnl), 2) as avg_pnl,
    ROUND(SUM(pnl), 2) as total_pnl
FROM momentum_context
GROUP BY context
ORDER BY
    CASE context
        WHEN 'After 3 wins' THEN 1
        WHEN 'After 2 wins' THEN 2
        WHEN 'After 1 win' THEN 3
        WHEN 'First trade' THEN 4
        WHEN 'After 1 loss' THEN 5
        WHEN 'After 2 losses' THEN 6
        WHEN 'After 3 losses' THEN 7
    END;

-- 6. FAT TAILS MONITORING (еженедельно)
SELECT
    'Profits' as type,
    COUNT(*) as count,
    ROUND((SELECT pnl FROM trades_history WHERE pnl > 0 ORDER BY pnl LIMIT 1 OFFSET (SELECT CAST(COUNT(*) * 0.50 AS INT) FROM trades_history WHERE pnl > 0)), 2) as p50,
    ROUND((SELECT pnl FROM trades_history WHERE pnl > 0 ORDER BY pnl LIMIT 1 OFFSET (SELECT CAST(COUNT(*) * 0.90 AS INT) FROM trades_history WHERE pnl > 0)), 2) as p90,
    ROUND((SELECT pnl FROM trades_history WHERE pnl > 0 ORDER BY pnl LIMIT 1 OFFSET (SELECT CAST(COUNT(*) * 0.95 AS INT) FROM trades_history WHERE pnl > 0)), 2) as p95,
    ROUND((SELECT pnl FROM trades_history WHERE pnl > 0 ORDER BY pnl LIMIT 1 OFFSET (SELECT CAST(COUNT(*) * 0.99 AS INT) FROM trades_history WHERE pnl > 0)), 2) as p99
FROM trades_history
WHERE pnl > 0
UNION ALL
SELECT
    'Losses' as type,
    COUNT(*) as count,
    ROUND((SELECT ABS(pnl) FROM trades_history WHERE pnl < 0 ORDER BY ABS(pnl) LIMIT 1 OFFSET (SELECT CAST(COUNT(*) * 0.50 AS INT) FROM trades_history WHERE pnl < 0)), 2) as p50,
    ROUND((SELECT ABS(pnl) FROM trades_history WHERE pnl < 0 ORDER BY ABS(pnl) LIMIT 1 OFFSET (SELECT CAST(COUNT(*) * 0.90 AS INT) FROM trades_history WHERE pnl < 0)), 2) as p90,
    ROUND((SELECT ABS(pnl) FROM trades_history WHERE pnl < 0 ORDER BY ABS(pnl) LIMIT 1 OFFSET (SELECT CAST(COUNT(*) * 0.95 AS INT) FROM trades_history WHERE pnl < 0)), 2) as p95,
    ROUND((SELECT ABS(pnl) FROM trades_history WHERE pnl < 0 ORDER BY ABS(pnl) LIMIT 1 OFFSET (SELECT CAST(COUNT(*) * 0.99 AS INT) FROM trades_history WHERE pnl < 0)), 2) as p99
FROM trades_history
WHERE pnl < 0;

-- 7. PARETO MONITORING (ежемесячно)
WITH profit_ranks AS (
    SELECT
        pnl,
        ROW_NUMBER() OVER (ORDER BY pnl DESC) as rn,
        SUM(pnl) OVER (ORDER BY pnl DESC) as cumulative_pnl,
        SUM(pnl) OVER () as total_pnl
    FROM trades_history
    WHERE status = 'CLOSED' AND pnl > 0
),
loss_ranks AS (
    SELECT
        ABS(pnl) as abs_pnl,
        ROW_NUMBER() OVER (ORDER BY ABS(pnl) DESC) as rn,
        SUM(ABS(pnl)) OVER (ORDER BY ABS(pnl) DESC) as cumulative_loss,
        SUM(ABS(pnl)) OVER () as total_loss
    FROM trades_history
    WHERE status = 'CLOSED' AND pnl < 0
)
SELECT
    'Profits - Top 20%' as metric,
    ROUND(MAX(cumulative_pnl) * 100.0 / MAX(total_pnl), 2) as percentage_of_total
FROM profit_ranks
WHERE rn <= (SELECT CAST(COUNT(*) * 0.20 AS INT) FROM trades_history WHERE pnl > 0)
UNION ALL
SELECT
    'Losses - Top 20%' as metric,
    ROUND(MAX(cumulative_loss) * 100.0 / MAX(total_loss), 2) as percentage_of_total
FROM loss_ranks
WHERE rn <= (SELECT CAST(COUNT(*) * 0.20 AS INT) FROM trades_history WHERE pnl < 0);

-- 8. КОРРЕЛЯЦИЯ МЕЖДУ ПОРТФЕЛЯМИ (ежемесячно)
WITH portfolio_returns AS (
    SELECT
        portfolio_id,
        CASE WHEN pnl > 0 THEN 1 ELSE 0 END as is_win,
        ROW_NUMBER() OVER (PARTITION BY portfolio_id ORDER BY entry_time) as rn
    FROM trades_history
    WHERE status = 'CLOSED'
    ORDER BY portfolio_id, entry_time
),
portfolio_pairs AS (
    SELECT
        a.portfolio_id as p1,
        b.portfolio_id as p2,
        a.is_win as win1,
        b.is_win as win2
    FROM portfolio_returns a
    JOIN portfolio_returns b ON a.rn = b.rn AND a.portfolio_id < b.portfolio_id
    WHERE a.rn <= 20
)
SELECT
    p1 as portfolio_1,
    p2 as portfolio_2,
    COUNT(*) as sample_size,
    ROUND(SUM(CASE WHEN win1 = win2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as agreement_pct,
    SUM(CASE WHEN win1 = 1 AND win2 = 1 THEN 1 ELSE 0 END) as both_wins
FROM portfolio_pairs
GROUP BY p1, p2
HAVING COUNT(*) >= 10
ORDER BY agreement_pct DESC
LIMIT 20;

-- 9. KELLY CRITERION MONITORING (еженедельно)
SELECT
    portfolio_id,
    COUNT(*) as trades,
    ROUND(SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as win_rate,
    ROUND(AVG(CASE WHEN pnl > 0 THEN pnl END), 2) as avg_win,
    ROUND(AVG(CASE WHEN pnl < 0 THEN pnl END), 2) as avg_loss,
    ROUND(
        (SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) * 1.0 / COUNT(*) * AVG(CASE WHEN pnl > 0 THEN pnl END) -
         (1 - SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) * 1.0 / COUNT(*) * ABS(AVG(CASE WHEN pnl < 0 THEN pnl END)))) /
        ABS(AVG(CASE WHEN pnl > 0 THEN pnl END)) * 100,
        2
    ) as kelly_pct,
    ROUND(SUM(pnl), 2) as total_pnl
FROM trades_history
WHERE status = 'CLOSED'
GROUP BY portfolio_id
HAVING COUNT(*) >= 10
ORDER BY kelly_pct DESC
LIMIT 15;

-- 10. АЛЕРТЫ (ежедневно)
-- Серии поражений >= 3
WITH loss_streaks AS (
    SELECT
        portfolio_id,
        COUNT(*) as streak_length
    FROM (
        SELECT
            portfolio_id,
            SUM(CASE WHEN LAG(is_win) OVER (PARTITION BY portfolio_id ORDER BY entry_time) = 1 OR LAG(is_win) OVER (PARTITION BY portfolio_id ORDER BY entry_time) IS NULL THEN 1 ELSE 0 END) OVER (PARTITION BY portfolio_id ORDER BY entry_time) as streak_group,
            is_win
        FROM (
            SELECT
                portfolio_id,
                CASE WHEN pnl > 0 THEN 1 ELSE 0 END as is_win,
                entry_time
            FROM trades_history
            WHERE status = 'CLOSED'
            ORDER BY portfolio_id, entry_time DESC
        )
        WHERE is_win = 0
    )
    GROUP BY portfolio_id, streak_group
    HAVING COUNT(*) >= 3
)
SELECT
    'ALERT: Loss Streak' as alert_type,
    portfolio_id,
    streak_length as value,
    'Consider reducing position size or taking a break' as recommendation
FROM loss_streaks
ORDER BY streak_length DESC;

-- Крупные убытки (> P90)
WITH large_losses AS (
    SELECT
        portfolio_id,
        pnl,
        (SELECT ABS(pnl) FROM trades_history WHERE pnl < 0 ORDER BY ABS(pnl) LIMIT 1 OFFSET (SELECT CAST(COUNT(*) * 0.90 AS INT) FROM trades_history WHERE pnl < 0)) as p90_loss
    FROM trades_history
    WHERE status = 'CLOSED' AND pnl < 0
)
SELECT
    'ALERT: Large Loss' as alert_type,
    portfolio_id,
    ROUND(pnl, 2) as value,
    'Loss exceeds P90 - review risk management' as recommendation
FROM large_losses
WHERE ABS(pnl) > p90_loss
ORDER BY pnl ASC
LIMIT 10;
