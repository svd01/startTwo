#!/usr/bin/env python3
"""
Финальная сводка по всем трем системам
"""

import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime

def get_system_stats(db_path, name):
    """Получить статистику системы"""
    if not Path(db_path).exists():
        return None

    conn = sqlite3.connect(db_path)

    # Статистика сделок
    trades_stats = conn.execute("""
        SELECT
            COUNT(*) as total_trades,
            SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as profitable,
            SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losing,
            ROUND(SUM(pnl), 2) as total_pnl,
            ROUND(AVG(pnl), 2) as avg_pnl,
            ROUND(MEDIAN(pnl), 2) as median_pnl
        FROM trades_history
        WHERE status = 'CLOSED'
    """).fetchone()

    # Статистика портфелей
    portfolio_stats = conn.execute("""
        SELECT
            COUNT(*) as total_portfolios,
            SUM(CASE WHEN total_pnl > 0 THEN 1 ELSE 0 END) as profitable_portfolios,
            SUM(CASE WHEN total_pnl < 0 THEN 1 ELSE 0 END) as losing_portfolios,
            ROUND(SUM(total_pnl), 2) as total_pnl
        FROM portfolio_stats
        WHERE total_trades > 0
    """).fetchone()

    conn.close()

    return {
        'name': name,
        'trades': trades_stats[0] or 0,
        'profitable_trades': trades_stats[1] or 0,
        'losing_trades': trades_stats[2] or 0,
        'total_pnl': trades_stats[3] or 0,
        'avg_pnl': trades_stats[4] or 0,
        'median_pnl': trades_stats[5] or 0,
        'portfolios': portfolio_stats[0] or 0,
        'profitable_portfolios': portfolio_stats[1] or 0,
        'losing_portfolios': portfolio_stats[2] or 0,
    }

print("=" * 100)
print("📊 ФИНАЛЬНАЯ СВОДКА ПО ВСЕМ СИСТЕМАМ")
print("=" * 100)
print(f"Время: {datetime.now().strftime('%H:%M:%S')}")
print()

systems = [
    ('/Users/svd/startTwo/trading_state.db', '🔸 ORIGINAL (Агрессивная)'),
    ('/Users/svd/startTwo/trading_state_optimized.db', '🔹 OPTIMIZED (Адаптивная)'),
    ('/Users/svd/startTwo/trading_state_ultimate.db', '🔷 ULTIMATE (Инсайты 35K+ сделок)')
]

results = []
for db_path, name in systems:
    stats = get_system_stats(db_path, name)
    if stats and stats['trades'] > 0:
        results.append(stats)
        print(f"{name}")
        print(f"  Сделок: {stats['trades']:,}")
        print(f"  PnL: {stats['total_pnl']:+,.2f}₽ (средний: {stats['avg_pnl']:+.2f}₽)")
        print(f"  Win Rate: {stats['profitable_trades']/stats['trades']*100:.1f}%")
        print(f"  Портфели: {stats['portfolios']} ({stats['profitable_portfolios']} прибыльных, {stats['losing_portfolios']} убыточных)")
        print()

if results:
    print("=" * 100)
    print("🎯 СРАВНЕНИЕ")
    print("=" * 100)

    # Сортировка по PnL
    results.sort(key=lambda x: x['total_pnl'], reverse=True)

    winner = results[0]
    print(f"\n🏆 ПОБЕДИТЕЛЬ: {winner['name']}")
    print(f"   PnL: {winner['total_pnl']:+,.2f}₽")
    print(f"   Win Rate: {winner['profitable_trades']/winner['trades']*100:.1f}%")
    print(f"   Прибыльных портфелей: {winner['profitable_portfolios']}/{winner['portfolios']}")

    if len(results) > 1:
        loser = results[-1]
        improvement = winner['total_pnl'] - loser['total_pnl']
        print(f"\n⚠️ ХУДШИЙ: {loser['name']}")
        print(f"   PnL: {loser['total_pnl']:+,.2f}₽")
        print(f"   Улучшение победителя: {improvement:+,.2f}₽ ({improvement/abs(loser['total_pnl'])*100:+.1f}%)")

print("\n" + "=" * 100)
print("💡 КЛЮЧЕВЫЕ ИНСАЙТЫ (35,000+ сделок)")
print("=" * 100)
print("""
1. BUY > SELL на ~60% (-0.05₽ vs -0.16₽ средний PnL)
2. Оптимальный размер позиции: 4800-12000₽
3. Лучшие тикеры: SELG (+2.82₽), RTKM (+1.46₽), PMSBP (+1.19₽)
4. Худшие тикеры: KAZT (-1.50₽), WUSH (-1.08₽), NKNC (-0.65₽)
5. Высокая волатильность ≠ Высокая прибыльность
6. Win Rate НЕ коррелирует с общей прибылью (-0.009)
""")

print("=" * 100)
print("⏰ РАБОТА ДО 18:00")
print("=" * 100)
print("""
🔸 ORIGINAL: остановлена
🔹 OPTIMIZED: остановлена
🔷 ULTIMATE: работает до 18:00

Мониторинг:
  tail -f logs/ultimate_trading_output.log

Статус:
  sqlite3 trading_state_ultimate.db "SELECT COUNT(*), ROUND(SUM(pnl),2) FROM trades_history WHERE status='CLOSED'"

Остановка:
  pkill -f launch_50_portfolios_ultimate
""")
