#!/bin/bash
# Быстрая проверка статуса ULTIMATE системы

echo "🚀 ULTIMATE SYSTEM STATUS"
echo "========================"
echo "Время: $(date '+%H:%M:%S')"
echo ""

# Проверка процесса
if pgrep -f "launch_50_portfolios_ultimate" > /dev/null; then
    echo "✅ Trading процесс: ЗАПУЩЕН"
else
    echo "❌ Trading процесс: ОСТАНОВЛЕН"
fi

# Проверка API
if pgrep -f "api_server_ultimate" > /dev/null; then
    echo "✅ API сервер: ЗАПУЩЕН (порт 5003)"
else
    echo "❌ API сервер: ОСТАНОВЛЕН"
fi

echo ""
echo "📊 СТАТИСТИКА:"
sqlite3 trading_state_ultimate.db << EOF
.mode column
.headers on
SELECT 'Сделок:' as metric, COUNT(*) as value FROM trades_history WHERE status='CLOSED'
UNION ALL
SELECT 'PnL (₽):', ROUND(SUM(pnl), 2) FROM trades_history WHERE status='CLOSED'
UNION ALL
SELECT 'Прибыльных:', SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) FROM trades_history WHERE status='CLOSED'
UNION ALL
SELECT 'Убыточных:', SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) FROM trades_history WHERE status='CLOSED'
UNION ALL
SELECT 'Портфели:', COUNT(*) FROM portfolio_stats WHERE total_trades > 0
UNION ALL
SELECT 'Прибыльных портфелей:', SUM(CASE WHEN total_pnl > 0 THEN 1 ELSE 0 END) FROM portfolio_stats
UNION ALL
SELECT 'Убыточных портфелей:', SUM(CASE WHEN total_pnl < 0 THEN 1 ELSE 0 END) FROM portfolio_stats;
EOF

echo ""
echo "🏆 ТОП-10 ПОРТФЕЛЕЙ:"
sqlite3 trading_state_ultimate.db "SELECT portfolio_name, total_trades, ROUND(total_pnl, 2) as pnl FROM portfolio_stats WHERE total_trades > 0 ORDER BY pnl DESC LIMIT 10" | column -t -s'|'

echo ""
echo "📈 ДАШБОРД:"
echo "   http://localhost:5003"
echo "   file:///Users/svd/startOne/detailed_trades_report_live.html"
echo ""
echo "📁 Логи:"
echo "   tail -f logs/ultimate_trading_output.log"
echo ""
