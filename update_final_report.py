#!/usr/bin/env python3
"""
Обновление итогового отчета данными реал-тайм торговли
"""

import json
import sqlite3
import pandas as pd
from datetime import datetime
from pathlib import Path

def update_final_report():
    """Обновить финальный отчет"""
    starttwo_dir = Path("/Users/svd/startTwo")
    startone_dir = Path("/Users/svd/startOne")

    # Загрузка исторических данных из startOne
    historical_file = startone_dir / "results" / "all_155_15m_results_20260323_183650.json"

    with open(historical_file, 'r') as f:
        historical_data = json.load(f)

    # Загрузка данных реал-тайм из startTwo
    db_path = starttwo_dir / "trading_state.db"

    if not db_path.exists():
        print("❌ База данных реал-тайм не найдена")
        return

    conn = sqlite3.connect(db_path)

    # Все сделки
    all_trades = pd.read_sql_query("""
        SELECT
            portfolio_id,
            ticker,
            strategy,
            action,
            entry_price,
            entry_time,
            exit_price,
            exit_time,
            quantity,
            pnl,
            status
        FROM trades_history
        ORDER BY entry_time DESC
    """, conn)

    # Статистика портфелей
    portfolio_stats = pd.read_sql_query("""
        SELECT
            portfolio_id,
            portfolio_name,
            initial_capital,
            current_capital,
            total_trades,
            profitable_trades,
            losing_trades,
            total_pnl,
            ROUND(current_capital / initial_capital * 100 - 100, 2) as return_pct,
            ROUND(CAST(profitable_trades AS REAL) / total_trades * 100, 2) as win_rate
        FROM portfolio_stats
        WHERE total_trades > 0
        ORDER BY total_pnl DESC
    """, conn)

    conn.close()

    # Создание объединенного отчета
    report = {
        "timestamp": datetime.now().isoformat(),
        "historical_data": {
            "source": "startOne - 15min intervals backtest",
            "total_tested": historical_data['total_tested'],
            "total_figi": historical_data['total_figi'],
            "profitable_strategies": len([s for s in historical_data['detailed'] if s['total_return'] > 0]),
            "losing_strategies": len([s for s in historical_data['detailed'] if s['total_return'] < 0])
        },
        "realtime_trading": {
            "source": "startTwo - 50 portfolios aggressive trading",
            "total_portfolios": len(portfolio_stats),
            "total_trades": len(all_trades),
            "closed_trades": len(all_trades[all_trades['status'] == 'CLOSED']),
            "open_positions": len(all_trades[all_trades['status'] == 'OPEN']),
            "total_pnl_rub": float(all_trades[all_trades['status'] == 'CLOSED']['pnl'].sum()) if len(all_trades) > 0 else 0,
            "profitable_trades": int(len(all_trades[(all_trades['status'] == 'CLOSED') & (all_trades['pnl'] > 0)])) if len(all_trades) > 0 else 0,
            "losing_trades": int(len(all_trades[(all_trades['status'] == 'CLOSED') & (all_trades['pnl'] < 0)])) if len(all_trades) > 0 else 0,
            "initial_capital": 4100000.0,  # 41 портфель × 100к
            "current_capital": float(portfolio_stats['current_capital'].sum()) if len(portfolio_stats) > 0 else 4100000.0
        },
        "top_20_portfolios": portfolio_stats.head(20).to_dict('records'),
        "worst_20_portfolios": portfolio_stats.tail(20).to_dict('records'),
        "recent_trades": all_trades.head(50).to_dict('records')
    }

    # Сохранение отчета
    report_dir = starttwo_dir / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # Полный отчет JSON
    with open(report_dir / f"final_combined_report_{timestamp}.json", 'w') as f:
        json.dump(report, f, indent=2, default=str)

    # CSV файлы
    all_trades.to_csv(report_dir / f"all_trades_realtime_{timestamp}.csv", index=False)
    portfolio_stats.to_csv(report_dir / f"portfolio_stats_realtime_{timestamp}.csv", index=False)

    # Печать отчета
    print("\n" + "=" * 100)
    print("📊 ИТОГОВЫЙ ОБЪЕДИНЕННЫЙ ОТЧЕТ")
    print("=" * 100)
    print()

    print("📈 ИСТОРИЧЕСКИЕ ДАННЫЕ (startOne):")
    print("-" * 100)
    print(f"Всего протестировано: {report['historical_data']['total_tested']}")
    print(f"FIGI: {report['historical_data']['total_figi']}")
    print(f"Прибыльных стратегий: {report['historical_data']['profitable_strategies']}")
    print(f"Убыточных стратегий: {report['historical_data']['losing_strategies']}")
    print()

    print("⚡ РЕАЛ-ТАЙМ ТОРГОВЛЯ (startTwo):")
    print("-" * 100)
    rt = report['realtime_trading']
    print(f"Портфелей: {rt['total_portfolios']}")
    print(f"Всего сделок: {rt['total_trades']}")
    print(f"Закрыто: {rt['closed_trades']}")
    print(f"Открыто: {rt['open_positions']}")
    print(f"Общий PnL: {rt['total_pnl_rub']:+.2f} руб.")
    print(f"Прибыльных: {rt['profitable_trades']}")
    print(f"Убыточных: {rt['losing_trades']}")
    print(f"Начальный капитал: {rt['initial_capital']:,.2f} руб.")
    print(f"Текущий капитал: {rt['current_capital']:,.2f} руб.")
    print(f"Доходность: {(rt['current_capital'] / rt['initial_capital'] - 1) * 100:+.2f}%")
    print()

    print("🏆 ТОП-20 ПОРТФЕЛЕЙ В РЕАЛ-ТАЙМ:")
    print("-" * 100)
    top_20 = pd.DataFrame(report['top_20_portfolios'])
    print(top_20[['portfolio_id', 'portfolio_name', 'total_trades', 'profitable_trades', 'losing_trades', 'total_pnl', 'return_pct', 'win_rate']].to_string(index=False))
    print()

    print("⚠️ ХУДШИЕ 20 ПОРТФЕЛЕЙ В РЕАЛ-ТАЙМ:")
    print("-" * 100)
    worst_20 = pd.DataFrame(report['worst_20_portfolios'])
    print(worst_20[['portfolio_id', 'portfolio_name', 'total_trades', 'profitable_trades', 'losing_trades', 'total_pnl', 'return_pct', 'win_rate']].to_string(index=False))
    print()

    print(f"✅ Отчеты сохранены в: {report_dir}")
    print(f"   - final_combined_report_{timestamp}.json")
    print(f"   - all_trades_realtime_{timestamp}.csv")
    print(f"   - portfolio_stats_realtime_{timestamp}.csv")
    print()
    print("=" * 100)


if __name__ == "__main__":
    update_final_report()
