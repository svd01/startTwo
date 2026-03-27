#!/usr/bin/env python3
"""
Глубокий анализ результатов торговли
"""

import sqlite3
import pandas as pd
import json
from pathlib import Path

DB_PATH = Path("/Users/svd/startTwo/trading_state.db")

def analyze_results():
    conn = sqlite3.connect(DB_PATH)

    # Загрузка статистики портфелей
    df = pd.read_sql_query("SELECT * FROM portfolio_stats", conn)

    # Извлечение тикера и стратегии из portfolio_name
    def parse_portfolio_name(name):
        parts = name.split('_')
        if len(parts) >= 4:
            ticker = parts[2]
            strategy = '_'.join(parts[3:])
        else:
            ticker = 'UNKNOWN'
            strategy = 'UNKNOWN'
        return ticker, strategy

    df[['ticker', 'strategy']] = df['portfolio_name'].apply(
        lambda x: pd.Series(parse_portfolio_name(x))
    )

    print("=" * 100)
    print("📊 ГЛУБОКИЙ АНАЛИЗ РЕЗУЛЬТАТОВ ТОРГОВЛИ")
    print("=" * 100)

    # 1. Анализ по стратегиям
    print("\n🎯 1. АНАЛИЗ ПО СТРАТЕГИЯМ")
    print("-" * 100)
    strategy_stats = df.groupby('strategy').agg({
        'portfolio_id': 'count',
        'total_trades': 'sum',
        'profitable_trades': 'sum',
        'losing_trades': 'sum',
        'total_pnl': ['mean', 'sum'],
        'win_rate': 'mean',
        'current_capital': 'mean'
    }).round(2)
    strategy_stats.columns = ['Портфели', 'Сделок', 'Прибыльных', 'Убыточных', 'Avg PnL', 'Total PnL', 'Avg WinRate', 'Avg Capital']
    strategy_stats = strategy_stats.sort_values('Avg PnL', ascending=False)
    print(strategy_stats)

    # 2. Анализ по тикерам
    print("\n📈 2. АНАЛИЗ ПО ТИКЕРАМ")
    print("-" * 100)
    ticker_stats = df.groupby('ticker').agg({
        'portfolio_id': 'count',
        'total_trades': 'sum',
        'total_pnl': ['mean', 'sum', 'std'],
        'win_rate': 'mean'
    }).round(2)
    ticker_stats.columns = ['Портфели', 'Сделок', 'Avg PnL', 'Total PnL', 'Std PnL', 'Avg WinRate']
    ticker_stats = ticker_stats.sort_values('Avg PnL', ascending=False)
    print(ticker_stats)

    # 3. Лучшие портфели
    print("\n🏆 3. ТОП-20 ЛУЧШИХ ПОРТФЕЛЕЙ")
    print("-" * 100)
    df['return_pct'] = (df['current_capital'] / df['initial_capital'] * 100 - 100).round(2)
    best = df.nlargest(20, 'total_pnl')[
        ['portfolio_name', 'ticker', 'strategy', 'total_trades', 'win_rate', 'total_pnl', 'return_pct']
    ].copy()
    print(best.to_string(index=False))

    # 4. Худшие портфели
    print("\n⚠️ 4. ТОП-20 ХУДШИХ ПОРТФЕЛЕЙ")
    print("-" * 100)
    worst = df.nsmallest(20, 'total_pnl')[
        ['portfolio_name', 'ticker', 'strategy', 'total_trades', 'win_rate', 'total_pnl', 'return_pct']
    ].copy()
    worst = worst.sort_values('total_pnl', ascending=True)
    print(worst.to_string(index=False))

    # 5. Корреляционный анализ
    print("\n🔗 5. КОРРЕЛЯЦИОННЫЙ АНАЛИЗ")
    print("-" * 100)
    numeric_df = df[['total_trades', 'profitable_trades', 'losing_trades', 'total_pnl', 'win_rate', 'sharpe']]
    corr = numeric_df.corr()
    print("Корреляция с PnL:")
    print(corr['total_pnl'].sort_values(ascending=False))

    # 6. Анализ волатильности по тикерам
    print("\n📊 6. ВОЛАТИЛЬНОСТЬ ПО ТИКЕРАМ (Std PnL)")
    print("-" * 100)
    volatility = df.groupby('ticker')['total_pnl'].std().sort_values(ascending=False)
    print(volatility.head(10))

    # 7. Соотношение прибыльных/убыточных по стратегиям
    print("\n⚖️ 7. СООТНОШЕНИЕ ПРИБЫЛЬНЫХ/УБЫТОЧНЫХ ПО СТРАТЕГИЯМ")
    print("-" * 100)
    for strategy in df['strategy'].unique():
        strat_df = df[df['strategy'] == strategy]
        profitable = len(strat_df[strat_df['total_pnl'] > 0])
        losing = len(strat_df[strat_df['total_pnl'] < 0])
        total = len(strat_df)
        avg_pnl = strat_df['total_pnl'].mean()
        print(f"{strategy}: {profitable}/{losing} (всего: {total}), Avg PnL: {avg_pnl:.2f}")

    # 8. Детальный анализ по сделкам
    print("\n📋 8. АНАЛИЗ ПО СДЕЛКАМ")
    print("-" * 100)
    trades_df = pd.read_sql_query("""
        SELECT
            portfolio_id,
            COUNT(*) as trades,
            SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as wins,
            SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losses,
            AVG(pnl) as avg_pnl,
            SUM(pnl) as total_pnl
        FROM trades_history
        WHERE status = 'CLOSED'
        GROUP BY portfolio_id
    """, conn)

    print(f"Всего закрытых сделок: {len(trades_df)}")
    print(f"Средний PnL на сделку: {trades_df['avg_pnl'].mean():.2f}")
    print(f"Среднее количество сделок на портфель: {trades_df['trades'].mean():.0f}")

    # 9. Рекомендации
    print("\n💡 9. РЕКОМЕНДАЦИИ ПО ОПТИМИЗАЦИИ")
    print("-" * 100)

    # Лучшие стратегии
    best_strategies = strategy_stats.nlargest(2, 'Avg PnL').index.tolist()
    print(f"✅ ЛУЧШИЕ СТРАТЕГИИ: {', '.join(best_strategies)}")

    # Лучшие тикеры
    best_tickers = ticker_stats.nlargest(5, 'Avg PnL').index.tolist()
    print(f"✅ ЛУЧШИЕ ТИКЕРЫ: {', '.join(best_tickers)}")

    # Тикеры с высокой волатильностью
    high_vol = volatility.head(5).index.tolist()
    print(f"⚠️  ТИКЕРЫ С ВЫСОКОЙ ВОЛАТИЛЬНОСТЬЮ: {', '.join(high_vol)}")

    # Оптимальный win rate
    best_wr = df.nlargest(10, 'total_pnl')['win_rate'].mean()
    print(f"📊 ОПТИМАЛЬНЫЙ WIN RATE: {best_wr:.1f}%")

    # Оптимальное количество сделок
    best_trades = df.nlargest(10, 'total_pnl')['total_trades'].mean()
    print(f"📊 ОПТИМАЛЬНОЕ КОЛИЧЕСТВО СДЕЛОК: {best_trades:.0f}")

    conn.close()

    # 10. Сохранение конфигурации для улучшенной версии
    print("\n💾 10. ГЕНЕРАЦИЯ КОНФИГУРАЦИИ ДЛЯ УЛУЧШЕННОЙ ВЕРСИИ")
    print("-" * 100)

    # Сохраняем лучшие стратегии и тикеры
    config = {
        'best_strategies': best_strategies,
        'best_tickers': best_tickers,
        'optimal_win_rate': float(best_wr),
        'optimal_trades': int(best_trades),
        'all_portfolios': df.to_dict('records')
    }

    config_path = Path("/Users/svd/startTwo/analysis_config.json")
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2, default=str)

    print(f"✅ Конфигурация сохранена: {config_path}")

    return config

if __name__ == "__main__":
    analyze_results()
