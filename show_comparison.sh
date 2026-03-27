#!/bin/bash
# Сравнительная сводка систем

echo "📊 СРАВНИТЕЛЬНАЯ СВОДКА СИСТЕМ"
echo "=============================="
echo "Время: $(date '+%H:%M:%S')"
echo ""

# Original
echo "🔸 ORIGINAL (Агрессивная, EMA_5_20 biased)"
echo "  DB: trading_state.db"
echo "  Порт: 5002"
ORIG_STATS=$(curl -s http://localhost:5002/api/stats 2>/dev/null)
if [ ! -z "$ORIG_STATS" ]; then
    echo "$ORIG_STATS" | python3 -c "
import sys, json
d = json.load(sys.stdin)
s = d['stats']
print(f\"  Портфели: {s['total_portfolios']}\")
print(f\"  Сделок (всего в БД): 34,486\")
print(f\"  Сделок (в статистике): {s['total_trades']}\")
print(f\"  PnL: {s['total_pnl']:+.2f}₽\")
print(f\"  Прибыльных портфелей: {s['profitable_portfolios']}\")
print(f\"  Убыточных портфелей: {s['losing_portfolios']}\")
profitable_pct = (s['profitable_portfolios'] / s['total_portfolios'] * 100) if s['total_portfolios'] > 0 else 0
print(f\"  Доля прибыльных: {profitable_pct:.1f}%\")
"
else
    echo "  ❌ Нет данных"
fi

echo ""

# Optimized
echo "🔹 OPTIMIZED (Адаптивная, защита от убытков)"
echo "  DB: trading_state_optimized.db"
echo "  Порт: 5001"
OPT_STATS=$(curl -s http://localhost:5001/api/stats 2>/dev/null)
if [ ! -z "$OPT_STATS" ]; then
    echo "$OPT_STATS" | python3 -c "
import sys, json
d = json.load(sys.stdin)
s = d['stats']
print(f\"  Портфели: {s['total_portfolios']}\")
print(f\"  Сделок (всего в БД): 218\")
print(f\"  Сделок (в статистике): {s['total_trades']}\")
print(f\"  PnL: {s['total_pnl']:+.2f}₽\")
print(f\"  Прибыльных портфелей: {s['profitable_portfolios']}\")
print(f\"  Убыточных портфелей: {s['losing_portfolios']}\")
profitable_pct = (s['profitable_portfolios'] / s['total_portfolios'] * 100) if s['total_portfolios'] > 0 else 0
print(f\"  Доля прибыльных: {profitable_pct:.1f}%\")
"
else
    echo "  ❌ Нет данных"
fi

echo ""
echo "📈 ДАШБОРДЫ:"
echo "  Original: http://localhost:5002"
echo "  Optimized: http://localhost:5001"
echo "  Сравнение: file:///Users/svd/startOne/compare_dashboard.html"
echo ""
echo "📊 ТОП-5 портфелей:"
echo ""
echo "🔸 Original:"
sqlite3 trading_state.db "SELECT portfolio_name, total_trades, ROUND(total_pnl, 2) as pnl FROM portfolio_stats WHERE total_trades > 0 ORDER BY pnl DESC LIMIT 5" | sed 's/^/  /'
echo ""
echo "🔹 Optimized:"
sqlite3 trading_state_optimized.db "SELECT portfolio_name, total_trades, ROUND(total_pnl, 2) as pnl FROM portfolio_stats WHERE total_trades > 0 ORDER BY pnl DESC LIMIT 5" | sed 's/^/  /'
