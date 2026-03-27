#!/usr/bin/env python3
"""
МАКСИМАЛЬНО ГЛУБОКИЙ АНАЛИЗ ДЛЯ ПОНИМАНИЯ ПАТТЕРНОВ
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
import json

class DeepAnalyzer:
    def __init__(self):
        self.db_orig = Path("/Users/svd/startTwo/trading_state.db")
        self.db_opt = Path("/Users/svd/startTwo/trading_state_optimized.db")

    def analyze_database(self, db_path, name):
        """Глубокий анализ одной БД"""
        print(f"\n{'='*100}")
        print(f"📊 ГЛУБОКИЙ АНАЛИЗ: {name}")
        print(f"{'='*100}")

        conn = sqlite3.connect(db_path)

        # 1. Загрузка всех закрытых сделок
        trades = pd.read_sql_query("""
            SELECT
                trade_id,
                portfolio_id,
                ticker,
                strategy,
                action,
                entry_price,
                exit_price,
                quantity,
                pnl,
                entry_time,
                exit_time,
                CAST(julianday(exit_time) - julianday(entry_time) * 24 * 60 * 60 AS INTEGER) as hold_time_sec
            FROM trades_history
            WHERE status = 'CLOSED'
            ORDER BY entry_time
        """, conn)

        if len(trades) == 0:
            print("❌ Нет закрытых сделок")
            return None

        # 2. Базовая статистика
        print(f"\n📈 БАЗОВАЯ СТАТИСТИКА:")
        print(f"Всего сделок: {len(trades)}")
        print(f"Прибыльных: {len(trades[trades.pnl > 0])} ({len(trades[trades.pnl > 0])/len(trades)*100:.1f}%)")
        print(f"Убыточных: {len(trades[trades.pnl < 0])} ({len(trades[trades.pnl < 0])/len(trades)*100:.1f}%)")
        print(f"Общий PnL: {trades.pnl.sum():.2f}₽")
        print(f"Средний PnL: {trades.pnl.mean():.2f}₽")
        print(f"Медианный PnL: {trades.pnl.median():.2f}₽")
        print(f"Std PnL: {trades.pnl.std():.2f}₽")

        # 3. Анализ по тикерам
        print(f"\n📊 АНАЛИЗ ПО ТИКЕРАМ:")
        ticker_stats = trades.groupby('ticker').agg({
            'pnl': ['count', 'sum', 'mean', 'std', 'min', 'max'],
            'entry_price': 'mean',
            'quantity': 'mean'
        }).round(2)
        ticker_stats.columns = ['Сделок', 'Total PnL', 'Avg PnL', 'Std', 'Min', 'Max', 'Avg Price', 'Avg Qty']
        ticker_stats = ticker_stats.sort_values('Avg PnL', ascending=False)
        print(ticker_stats.to_string())

        # 4. Анализ по стратегиям
        print(f"\n🎯 АНАЛИЗ ПО СТРАТЕГИЯМ:")
        strategy_stats = trades.groupby('strategy').agg({
            'pnl': ['count', 'sum', 'mean', 'std'],
            'quantity': 'mean'
        }).round(2)
        strategy_stats.columns = ['Сделок', 'Total PnL', 'Avg PnL', 'Std', 'Avg Qty']
        strategy_stats = strategy_stats.sort_values('Avg PnL', ascending=False)
        print(strategy_stats.to_string())

        # 5. Анализ по action (BUY/SELL)
        print(f"\n📈 АНАЛИЗ ПО ТИПУ СДЕЛКИ:")
        action_stats = trades.groupby('action').agg({
            'pnl': ['count', 'sum', 'mean']
        }).round(2)
        action_stats.columns = ['Сделок', 'Total PnL', 'Avg PnL']
        print(action_stats.to_string())

        # 6. Анализ по размеру позиции
        print(f"\n💰 АНАЛИЗ ПО РАЗМЕРУ ПОЗИЦИИ:")
        trades['position_value'] = trades['entry_price'] * trades['quantity']
        trades['pnl_pct'] = (trades['pnl'] / trades['position_value'] * 100)

        pos_size_bins = pd.qcut(trades['position_value'], q=5, duplicates='drop')
        pos_analysis = trades.groupby(pos_size_bins).agg({
            'pnl': ['count', 'sum', 'mean'],
            'pnl_pct': 'mean'
        }).round(2)
        pos_analysis.columns = ['Сделок', 'Total PnL', 'Avg PnL', 'Avg PnL %']
        print(pos_analysis.to_string())

        # 7. Временной анализ (если есть hold_time_sec)
        if 'hold_time_sec' in trades.columns:
            print(f"\n⏰ АНАЛИЗ ПО ВРЕМЕНИ УДЕРЖАНИЯ:")
            hold_bins = pd.qcut(trades['hold_time_sec'], q=4, duplicates='drop')
            hold_analysis = trades.groupby(hold_bins).agg({
                'pnl': ['count', 'sum', 'mean']
            }).round(2)
            hold_analysis.columns = ['Сделок', 'Total PnL', 'Avg PnL']
            print(hold_analysis.to_string())

        # 8. Анализ последовательностей (серии)
        print(f"\n🔄 АНАЛИЗ СЕРИЙ:")
        trades_sorted = trades.sort_values(['portfolio_id', 'entry_time'])
        trades_sorted['result'] = trades_sorted['pnl'].apply(lambda x: 'W' if x > 0 else 'L')

        series_stats = {}
        for portfolio_id in trades_sorted['portfolio_id'].unique():
            port_trades = trades_sorted[trades_sorted['portfolio_id'] == portfolio_id]
            results = port_trades['result'].tolist()

            # Подсчет серий
            current_streak = 1
            max_win_streak = 0
            max_loss_streak = 0

            for i in range(1, len(results)):
                if results[i] == results[i-1]:
                    current_streak += 1
                else:
                    if results[i-1] == 'W':
                        max_win_streak = max(max_win_streak, current_streak)
                    else:
                        max_loss_streak = max(max_loss_streak, current_streak)
                    current_streak = 1

            # Последняя серия
            if results:
                if results[-1] == 'W':
                    max_win_streak = max(max_win_streak, current_streak)
                else:
                    max_loss_streak = max(max_loss_streak, current_streak)

            series_stats[portfolio_id] = {
                'max_win_streak': max_win_streak,
                'max_loss_streak': max_loss_streak
            }

        series_df = pd.DataFrame(series_stats).T
        print(f"Максимальная серия побед: {series_df['max_win_streak'].max()}")
        print(f"Максимальная серия поражений: {series_df['max_loss_streak'].max()}")
        print(f"Средняя макс. серия побед: {series_df['max_win_streak'].mean():.1f}")
        print(f"Средняя макс. серия поражений: {series_df['max_loss_streak'].mean():.1f}")

        # 9. Корреляционный анализ
        print(f"\n🔗 КОРРЕЛЯЦИОННЫЙ АНАЛИЗ:")
        numeric_cols = ['entry_price', 'exit_price', 'quantity', 'pnl', 'position_value', 'pnl_pct']
        corr_matrix = trades[numeric_cols].corr()
        print("Корреляция с PnL:")
        print(corr_matrix['pnl'].sort_values(ascending=False))

        # 10. Квантильный анализ
        print(f"\n📊 КВАНТИЛЬНЫЙ АНАЛИЗ PnL:")
        print(f"10% перцентиль: {trades['pnl'].quantile(0.1):.2f}₽")
        print(f"25% перцентиль: {trades['pnl'].quantile(0.25):.2f}₽")
        print(f"50% перцентиль (медиана): {trades['pnl'].quantile(0.5):.2f}₽")
        print(f"75% перцентиль: {trades['pnl'].quantile(0.75):.2f}₽")
        print(f"90% перцентиль: {trades['pnl'].quantile(0.9):.2f}₽")
        print(f"95% перцентиль: {trades['pnl'].quantile(0.95):.2f}₽")
        print(f"99% перцентиль: {trades['pnl'].quantile(0.99):.2f}₽")

        # 11. Анализ волатильности по тикерам
        print(f"\n📈 ВОЛАТИЛЬНОСТЬ ПО ТИКЕРАМ (Std PnL):")
        ticker_volatility = trades.groupby('ticker')['pnl'].std().sort_values(ascending=False)
        print(ticker_volatility.head(10).to_string())

        # 12. Best/Worst trades
        print(f"\n🏆 ЛУЧШИЕ 10 СДЕЛОК:")
        best_trades = trades.nlargest(10, 'pnl')[['ticker', 'strategy', 'action', 'pnl', 'pnl_pct']]
        print(best_trades.to_string(index=False))

        print(f"\n⚠️ ХУДШИЕ 10 СДЕЛОК:")
        worst_trades = trades.nsmallest(10, 'pnl')[['ticker', 'strategy', 'action', 'pnl', 'pnl_pct']]
        print(worst_trades.to_string(index=False))

        conn.close()

        return {
            'trades': trades,
            'ticker_stats': ticker_stats,
            'strategy_stats': strategy_stats,
            'action_stats': action_stats,
            'series_stats': series_stats
        }

    def compare_databases(self):
        """Сравнить две БД"""
        print(f"\n{'='*100}")
        print(f"📊 СРАВНИТЕЛЬНЫЙ АНАЛИЗ")
        print(f"{'='*100}")

        orig_data = self.analyze_database(self.db_orig, "ORIGINAL")
        opt_data = self.analyze_database(self.db_opt, "OPTIMIZED")

        if orig_data and opt_data:
            print(f"\n{'='*100}")
            print(f"🎯 КЛЮЧЕВЫЕ РАЗЛИЧИЯ")
            print(f"{'='*100}")

            orig_trades = orig_data['trades']
            opt_trades = opt_data['trades']

            print(f"\n📊 СРАВНЕНИЕ PnL:")
            print(f"Original: {orig_trades.pnl.sum():.2f}₽ (средний: {orig_trades.pnl.mean():.2f}₽)")
            print(f"Optimized: {opt_trades.pnl.sum():.2f}₽ (средний: {opt_trades.pnl.mean():.2f}₽)")
            print(f"Разница: {opt_trades.pnl.sum() - orig_trades.pnl.sum():.2f}₽")

            print(f"\n📊 СРАВНЕНИЕ WIN RATE:")
            orig_wr = len(orig_trades[orig_trades.pnl > 0]) / len(orig_trades) * 100
            opt_wr = len(opt_trades[opt_trades.pnl > 0]) / len(opt_trades) * 100
            print(f"Original: {orig_wr:.1f}%")
            print(f"Optimized: {opt_wr:.1f}%")
            print(f"Разница: {opt_wr - orig_wr:+.1f} пп")

            print(f"\n📊 СРАВНЕНИЕ СТРАТЕГИЙ:")
            print("\nOriginal:")
            print(orig_data['strategy_stats'].to_string())
            print("\nOptimized:")
            print(opt_data['strategy_stats'].to_string())

        return orig_data, opt_data

    def generate_insights(self, orig_data, opt_data):
        """Генерация инсайтов для улучшения"""
        print(f"\n{'='*100}")
        print(f"💡 ИНСАЙТЫ ДЛЯ УЛУЧШЕНИЯ СИСТЕМЫ")
        print(f"{'='*100}")

        if not orig_data or not opt_data:
            print("Недостаточно данных для анализа")
            return {}

        trades = pd.concat([orig_data['trades'], opt_data['trades']])

        insights = {}

        # 1. Лучшие тикеры
        ticker_performance = trades.groupby('ticker')['pnl'].agg(['mean', 'sum', 'count'])
        ticker_performance = ticker_performance[ticker_performance['count'] >= 10]  # Минимум 10 сделок
        best_tickers = ticker_performance.nlargest(10, 'mean').index.tolist()
        worst_tickers = ticker_performance.nsmallest(10, 'mean').index.tolist()

        insights['best_tickers'] = best_tickers
        insights['worst_tickers'] = worst_tickers

        print(f"\n✅ ЛУЧШИЕ ТИКЕРЫ (минимум 10 сделок):")
        for ticker in best_tickers:
            stats = ticker_performance.loc[ticker]
            print(f"  {ticker}: средний PnL {stats['mean']:.2f}₽, всего {stats['count']} сделок")

        print(f"\n⚠️ ХУДШИЕ ТИКЕРЫ (минимум 10 сделок):")
        for ticker in worst_tickers:
            stats = ticker_performance.loc[ticker]
            print(f"  {ticker}: средний PnL {stats['mean']:.2f}₽, всего {stats['count']} сделок")

        # 2. Лучшие стратегии
        strategy_performance = trades.groupby('strategy')['pnl'].agg(['mean', 'sum', 'count'])
        best_strategies = strategy_performance.nlargest(3, 'mean').index.tolist()
        worst_strategies = strategy_performance.nsmallest(3, 'mean').index.tolist()

        insights['best_strategies'] = best_strategies
        insights['worst_strategies'] = worst_strategies

        print(f"\n✅ ЛУЧШИЕ СТРАТЕГИИ:")
        for strategy in best_strategies:
            stats = strategy_performance.loc[strategy]
            print(f"  {strategy}: средний PnL {stats['mean']:.2f}₽")

        print(f"\n⚠️ ХУДШИЕ СТРАТЕГИИ:")
        for strategy in worst_strategies:
            stats = strategy_performance.loc[strategy]
            print(f"  {strategy}: средний PnL {stats['mean']:.2f}₽")

        # 3. Лучший action
        action_performance = trades.groupby('action')['pnl'].agg(['mean', 'sum', 'count'])
        best_action = action_performance['mean'].idxmax()
        insights['best_action'] = best_action

        print(f"\n✅ ЛУЧШИЙ ТИП СДЕЛКИ:")
        print(f"  {best_action}: средний PnL {action_performance.loc[best_action, 'mean']:.2f}₽")

        # 4. Оптимальный размер позиции
        trades['position_value'] = trades['entry_price'] * trades['quantity']
        pos_bins = pd.qcut(trades['position_value'], q=5, duplicates='drop')
        pos_performance = trades.groupby(pos_bins)['pnl'].mean()
        best_pos_range = pos_performance.idxmax()
        insights['best_position_range'] = str(best_pos_range)

        print(f"\n✅ ОПТИМАЛЬНЫЙ РАЗМЕР ПОЗИЦИИ:")
        print(f"  {best_pos_range}: средний PnL {pos_performance.max():.2f}₽")

        # 5. Паттерны успешных сделок
        profitable_trades = trades[trades['pnl'] > 0]
        losing_trades = trades[trades['pnl'] < 0]

        print(f"\n📊 ПАТТЕРНЫ ПРИБЫЛЬНЫХ СДЕЛОК:")
        print(f"  Средний PnL: {profitable_trades['pnl'].mean():.2f}₽")
        print(f"  Средний размер: {profitable_trades['position_value'].mean():.0f}₽")
        print(f"  Распределение по стратегиям:")
        print(f"    {profitable_trades.groupby('strategy').size()}")

        print(f"\n📊 ПАТТЕРНЫ УБЫТОЧНЫХ СДЕЛОК:")
        print(f"  Средний PnL: {losing_trades['pnl'].mean():.2f}₽")
        print(f"  Средний размер: {losing_trades['position_value'].mean():.0f}₽")
        print(f"  Распределение по стратегиям:")
        print(f"    {losing_trades.groupby('strategy').size()}")

        # 6. Рекомендации
        print(f"\n💡 РЕКОМЕНДАЦИИ:")
        print(f"  1. Фокус на лучших тикерах: {', '.join(best_tickers[:5])}")
        print(f"  2. Предпочитать лучшие стратегии: {', '.join(best_strategies)}")
        print(f"  3. Избегать худших стратегий: {', '.join(worst_strategies)}")
        print(f"  4. Оптимальный размер позиции: {best_pos_range}")
        print(f"  5. Предпочитать {best_action} сделки")

        return insights

if __name__ == "__main__":
    analyzer = DeepAnalyzer()
    orig_data, opt_data = analyzer.compare_databases()
    insights = analyzer.generate_insights(orig_data, opt_data)

    # Сохранение инсайтов
    insights_path = Path("/Users/svd/startTwo/deep_insights.json")
    with open(insights_path, 'w') as f:
        json.dump(insights, f, indent=2, default=str)

    print(f"\n✅ Инсайты сохранены: {insights_path}")
