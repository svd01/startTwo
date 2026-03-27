#!/bin/bash
# Запуск АГРЕССИВНОЙ торговли 50 портфелей

cd /Users/svd/startTwo

echo "🚀 ЗАПУСК АГРЕССИВНОЙ ТОРГОВЛИ 50 ПОРТФЕЛЕЙ"
echo "========================================="
echo "Время запуска: $(date '+%H:%M:%S')"
echo "Работа до: 18:00:00"
echo "⚡ Сделки каждые 20 секунд (частота снижена в 2 раза)"
echo "⚡ Закрытие через 60-120 секунд"
echo ""

# Остановить предыдущие
pkill -f launch_50_portfolios 2>/dev/null
sleep 2

# Запустить агрессивную версию
nohup python3 launch_50_portfolios_aggressive.py > logs/aggressive_trading_output.log 2>&1 &

PID=$!
echo $PID > .trading_pid

echo "✅ Запущен процесс PID: $PID"
echo "📁 Лог: logs/aggressive_trading_output.log"
echo ""
echo "🔍 Мониторинг в реальном времени:"
echo "  tail -f logs/aggressive_trading_output.log"
echo ""
echo "📊 Проверка статуса:"
echo "  ./check_trading_status.sh"
echo ""
echo "⏹️ Остановка:"
echo "  ./stop_trading.sh"
echo ""

echo "📊 Статус через 30 секунд..."
sleep 30

tail -50 logs/aggressive_trading_output.log
