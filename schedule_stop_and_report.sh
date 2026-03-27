#!/bin/bash
# Автоматическая остановка в 18:00 и генерация отчета

cd /Users/svd/startTwo

TARGET_TIME=$(date -d "today 18:00" +%s 2>/dev/null || echo "$(date +%s) + ((18 - $(date +%H)) * 3600))" | bc)
CURRENT_TIME=$(date +%s)

if [ $CURRENT_TIME -lt $TARGET_TIME ]; then
    SECONDS_LEFT=$((TARGET_TIME - CURRENT_TIME))
    HOURS=$((SECONDS_LEFT / 3600))
    MINUTES=$(((SECONDS_LEFT % 3600) / 60))
    echo "⏰ До 18:00 осталось: ${HOURS}ч ${MINUTES}мин"
    echo "📝 Скрипт запланирован на 18:00"
else
    echo "⏰ Уже 18:00+, остановка торговли..."
    ./stop_trading.sh
    exit 0
fi

# Показать текущую статистику
echo ""
echo "📊 ТЕКУЩАЯ СТАТИСТИКА:"
echo "====================="
sqlite3 trading_state.db "
SELECT
    'Всего сделок: ' || COUNT(*) ||
    ' | Прибыльных: ' || SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) ||
    ' | Убыточных: ' || SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) ||
    ' | Общий PnL: ' || printf('%.2f', SUM(pnl)) || ' руб.'
FROM trades_history
WHERE status = 'CLOSED';
"

echo ""
echo "🏆 ТОП-10 ПОРТФЕЛЕЙ:"
echo "===================="
sqlite3 -header -column trading_state.db "
SELECT
    portfolio_id as ID,
    substr(portfolio_name, 1, 25) as Portfolio,
    total_trades as Trades,
    profitable_trades as Win,
    losing_trades as Loss,
    printf('%+.2f', total_pnl) as PnL,
    printf('%.2f%%', return_pct) as Return
FROM portfolio_stats
WHERE total_trades > 0
ORDER BY total_pnl DESC
LIMIT 10;
"

echo ""
echo "✅ Торговля продолжается до 18:00"
echo "📁 Для ручной остановки: ./stop_trading.sh"
echo "🔍 Для мониторинга: tail -f logs/aggressive_trading_output.log"
