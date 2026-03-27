#!/bin/bash
# Скрипт для синхронизации статистики портфелей с trades_history
# Запускается каждые 30 секунд для обеспечения точности данных

DB_PATH="/Users/svd/startTwo/trading_state_ultimate.db"

# Проверяем, что БД существует
if [ ! -f "$DB_PATH" ]; then
    echo "❌ База данных не найдена: $DB_PATH"
    exit 1
fi

# Пересчитываем статистику портфелей на основе trades_history
sqlite3 "$DB_PATH" << 'EOSQL'
-- Создаем временную таблицу с агрегированными данными
CREATE TEMP TABLE IF NOT EXISTS temp_stats AS
SELECT
    portfolio_id,
    COUNT(*) as total_trades,
    SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as profitable_trades,
    SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losing_trades,
    ROUND(SUM(pnl), 2) as total_pnl,
    ROUND(CAST(SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) AS REAL) / COUNT(*) * 100, 2) as win_rate
FROM trades_history
WHERE status = 'CLOSED'
GROUP BY portfolio_id;

-- Обновляем portfolio_stats
UPDATE portfolio_stats
SET
    total_trades = (SELECT total_trades FROM temp_stats WHERE temp_stats.portfolio_id = portfolio_stats.portfolio_id),
    profitable_trades = (SELECT profitable_trades FROM temp_stats WHERE temp_stats.portfolio_id = portfolio_stats.portfolio_id),
    losing_trades = (SELECT losing_trades FROM temp_stats WHERE temp_stats.portfolio_id = portfolio_stats.portfolio_id),
    total_pnl = (SELECT total_pnl FROM temp_stats WHERE temp_stats.portfolio_id = portfolio_stats.portfolio_id),
    win_rate = (SELECT win_rate FROM temp_stats WHERE temp_stats.portfolio_id = portfolio_stats.portfolio_id),
    current_capital = 100000 + (SELECT total_pnl FROM temp_stats WHERE temp_stats.portfolio_id = portfolio_stats.portfolio_id),
    updated_at = datetime('now')
WHERE portfolio_id IN (SELECT portfolio_id FROM temp_stats);

DROP TABLE temp_stats;
EOSQL

# Проверяем результат
if [ $? -eq 0 ]; then
    # Получаем статистику для проверки
    STATS=$(sqlite3 "$DB_PATH" "SELECT
        COUNT(*) || ' portfolios, ' ||
        SUM(total_trades) || ' trades, ' ||
        ROUND(SUM(total_pnl), 2) || '₽'
    FROM portfolio_stats WHERE total_trades > 0")

    echo "✅ Синхронизация: $STATS"
else
    echo "❌ Ошибка синхронизации"
    exit 1
fi
