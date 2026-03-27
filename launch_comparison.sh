#!/bin/bash
# Запуск обеих систем для сравнения

cd /Users/svd/startTwo

echo "🚀 ЗАПУК СРАВНИТЕЛЬНОГО ТЕСТИРОВАНИЯ"
echo "===================================="
echo "Время запуска: $(date '+%H:%M:%S')"
echo "Работа до: 18:00:00"
echo ""

# Остановить предыдущие
pkill -f "launch_50_portfolios" 2>/dev/null
sleep 2

# Запустить Original систему (если не запущена)
if ! pgrep -f "launch_50_portfolios_aggressive.py" > /dev/null; then
    echo "🔸 Запуск ORIGINAL системы..."
    nohup python3 launch_50_portfolios_aggressive.py > logs/original_trading.log 2>&1 &
    ORIG_PID=$!
    echo "   PID: $ORIG_PID"
    echo "   Лог: logs/original_trading.log"
    echo "   DB: trading_state.db"
else
    echo "✅ ORIGINAL система уже запущена"
fi

echo ""

# Запустить Optimized систему (если не запущена)
if ! pgrep -f "launch_50_portfolios_optimized.py" > /dev/null; then
    echo "🔹 Запуск OPTIMIZED системы..."
    nohup python3 launch_50_portfolios_optimized.py > logs/optimized_trading.log 2>&1 &
    OPT_PID=$!
    echo "   PID: $OPT_PID"
    echo "   Лог: logs/optimized_trading.log"
    echo "   DB: trading_state_optimized.db"
else
    echo "✅ OPTIMIZED система уже запущена"
fi

echo ""
echo "📊 ДАШБОРДЫ:"
echo "   Original: http://localhost:5002"
echo "   Optimized: http://localhost:5001"
echo "   Сравнение: file:///Users/svd/startOne/compare_dashboard.html"
echo ""
echo "📊 Мониторинг:"
echo "   tail -f logs/original_trading.log"
echo "   tail -f logs/optimized_trading.log"
echo ""
echo "⏹️ Остановка:"
echo "   pkill -f launch_50_portfolios"
echo ""
