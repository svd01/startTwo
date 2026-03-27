#!/bin/bash
# Остановка торговли и генерация отчета

cd /Users/svd/startTwo

echo "🛑 ОСТАНОВКА ТОРГОВЛИ"
echo "===================="

# Read PID
if [ -f .trading_pid ]; then
    PID=$(cat .trading_pid)
    echo "Остановка процесса $PID..."
    kill $PID 2>/dev/null
    rm .trading_pid
    echo "✅ Процесс остановлен"
else
    # Kill by name
    pkill -f launch_50_portfolios.py
    echo "✅ Процессы остановлены"
fi

echo ""
echo "📊 ГЕНЕРАЦИЯ ФИНАЛЬНОГО ОТЧЕТА"
echo "=============================="

# Show latest log
if [ -f logs/trading_output.log ]; then
    echo ""
    echo "Последние записи лога:"
    echo "----------------------"
    tail -30 logs/trading_output.log
fi

# Check for reports
echo ""
echo "📁 Отчеты:"
ls -lh reports/ 2>/dev/null | tail -10

echo ""
echo "✅ Торговля остановлена"
