#!/bin/bash
# Финальная проверка статуса всех систем

echo "🎯 ФИНАЛЬНАЯ СВОДКА - ВСЕ СИСТЕМЫ"
echo "===================================="
echo "Время: $(date '+%H:%M:%S')"
echo ""

# Проверка процессов
echo "🔄 СТАТУС ПРОЦЕССОВ:"
if pgrep -f "launch_50_portfolios_final" > /dev/null; then
    echo "  ✅ FINAL ENHANCED: ЗАПУЩЕН (PID: $(pgrep -f 'launch_50_portfolios_final' | head -1))"
else
    echo "  ❌ FINAL ENHANCED: ОСТАНОВЛЕН"
fi

if pgrep -f "api_server_final" > /dev/null; then
    echo "  ✅ API сервер: ЗАПУЩЕН (порт 5004)"
else
    echo "  ❌ API сервер: ОСТАНОВЛЕН"
fi
echo ""

# Статистика всех систем
echo "📊 СТАТИСТИКА ВСЕХ СИСТЕМ:"
echo ""

echo "🔸 ORIGINAL (trading_state.db):"
if [ -f "trading_state.db" ]; then
    sqlite3 trading_state.db "SELECT '  Сделок: ' || COUNT(*) || ', PnL: ' || ROUND(SUM(pnl), 2) || '₽' FROM trades_history WHERE status='CLOSED'"
else
    echo "  БД не найдена"
fi
echo ""

echo "🔹 OPTIMIZED (trading_state_optimized.db):"
if [ -f "trading_state_optimized.db" ]; then
    sqlite3 trading_state_optimized.db "SELECT '  Сделок: ' || COUNT(*) || ', PnL: ' || ROUND(SUM(pnl), 2) || '₽' FROM trades_history WHERE status='CLOSED'"
else
    echo "  БД не найдена"
fi
echo ""

echo "🔷 ULTIMATE (trading_state_ultimate.db):"
if [ -f "trading_state_ultimate.db" ]; then
    sqlite3 trading_state_ultimate.db "SELECT '  Сделок: ' || COUNT(*) || ', PnL: ' || ROUND(SUM(pnl), 2) || '₽' FROM trades_history WHERE status='CLOSED'"
else
    echo "  БД не найдена"
fi
echo ""

echo "🔶 FINAL ENHANCED (trading_state_final.db):"
if [ -f "trading_state_final.db" ]; then
    sqlite3 trading_state_final.db "SELECT '  Сделок: ' || COUNT(*) || ', PnL: ' || ROUND(SUM(pnl), 2) || '₽' FROM trades_history WHERE status='CLOSED'"
else
    echo "  БД не найдена"
fi
echo ""

# Лучшая система
echo "🏆 ЛУЧШАЯ СИСТЕМА:"
BEST_SYSTEM="ORIGINAL"
BEST_PNL=-4155
BEST_TRADES=34648

check_system() {
    local db=$1
    local name=$2
    if [ -f "$db" ]; then
        local trades=$(sqlite3 "$db" "SELECT COUNT(*) FROM trades_history WHERE status='CLOSED'")
        local pnl=$(sqlite3 "$db" "SELECT ROUND(SUM(pnl), 2) FROM trades_history WHERE status='CLOSED'")
        echo "$name|$trades|$pnl"
    fi
}

ORIGINAL=$(check_system "trading_state.db" "ORIGINAL")
OPTIMIZED=$(check_system "trading_state_optimized.db" "OPTIMIZED")
ULTIMATE=$(check_system "trading_state_ultimate.db" "ULTIMATE")
FINAL=$(check_system "trading_state_final.db" "FINAL")

# Сортировка по PnL
echo "$ORIGINAL
$OPTIMIZED
$ULTIMATE
$FINAL" | sort -t'|' -k3 -nr | head -1 | IFS='|' read -r name trades pnl
echo "  📊 $name: $trades сделок, $pnl₽"
echo ""

echo "📊 ДАШБОРДЫ:"
echo "  FINAL: http://localhost:5004"
echo "  Ultimate: http://localhost:5003"
echo "  Optimized: http://localhost:5002"
echo "  Original: http://localhost:5001 (если работает)"
echo ""

echo "⏰ ВРЕМЯ ДО ОСТАНОВКИ:"
CURRENT_HOUR=$(date '+%H')
CURRENT_MIN=$(date '+%M')
if [ "$CURRENT_HOUR" -lt 18 ]; then
    MINUTES_TO_18=$(( (18 - CURRENT_HOUR) * 60 - CURRENT_MIN ))
    echo "  Осталось: $MINUTES_TO_18 минут до 18:00"
else
    echo "  ⏰ Время уже после 18:00"
fi
echo ""

echo "📁 ПОЛНЫЕ ОТЧЕТЫ:"
echo "  /Users/svd/startTwo/FINAL_REPORT.md"
echo "  /Users/svd/startTwo/TRADING_ANALYSIS_REPORT.md"
echo "  /Users/svd/startTwo/KEY_METRICS_SUMMARY.md"
