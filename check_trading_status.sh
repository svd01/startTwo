#!/bin/bash
# Проверка статуса торговли

cd /Users/svd/startTwo

echo "📊 СТАТУС ТОРГОВЛИ"
echo "=================="
echo "Время: $(date '+%H:%M:%S')"
echo "До 18:00: $(date -d 'today 18:00' +%H:%M:%S 2>/dev/null || echo '18:00:00')"
echo ""

# Check if running
if [ -f .trading_pid ]; then
    PID=$(cat .trading_pid)
    if ps -p $PID > /dev/null; then
        echo "✅ Статус: ЗАПУЩЕНО (PID: $PID)"
    else
        echo "❌ Статус: ОСТАНОВЛЕНО (PID файл устарел)"
        rm .trading_pid
    fi
else
    if pgrep -f launch_50_portfolios.py > /dev/null; then
        echo "✅ Статус: ЗАПУЩЕНО"
    else
        echo "❌ Статус: ОСТАНОВЛЕНО"
    fi
fi

echo ""
echo "📈 ПОСЛЕДНИЕ СДЕЛКИ:"
echo "-------------------"

# Check DB
if [ -f trading_state.db ]; then
    echo ""
    echo "Всего сделок:"
    sqlite3 trading_state.db "SELECT COUNT(*) FROM trades_history;" 2>/dev/null || echo "Нет данных"

    echo ""
    echo "Последние 10 сделок:"
    sqlite3 -header -column trading_state.db "
    SELECT
        substr(entry_time, 12, 8) as time,
        ticker,
        strategy,
        action,
        quantity,
        printf('%.2f', entry_price) as price,
        status
    FROM trades_history
    ORDER BY entry_time DESC
    LIMIT 10;
    " 2>/dev/null || echo "Нет сделок"

    echo ""
    echo "Статистика по портфелям (ТОП-10):"
    sqlite3 -header -column trading_state.db "
    SELECT
        portfolio_id,
        substr(portfolio_name, 1, 30) as name,
        total_trades,
        profitable_trades,
        losing_trades,
        printf('%+.2f', total_pnl) as pnl,
        printf('%.2f%%', current_capital / initial_capital * 100 - 100) as return
    FROM portfolio_stats
    WHERE total_trades > 0
    ORDER BY total_pnl DESC
    LIMIT 10;
    " 2>/dev/null || echo "Нет статистики"
else
    echo "База данных не найдена"
fi

echo ""
echo "📁 Файлы:"
ls -lh trading_state.db reports/*.csv 2>/dev/null | tail -5

echo ""
echo "📝 Логи:"
tail -10 logs/trading_output.log 2>/dev/null || echo "Нет логов"
