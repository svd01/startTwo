#!/usr/bin/env python3
"""
ТЕСТ 90 ДНЕЙ БЕЗ ФИЛЬТРОВ
=========================
"""

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))

# ИМПОРТИРУЕМ НАПРЯМУЮ БЭКТЕСТ БЕЗ ФИЛЬТРОВ
from backtesting import Backtest, Strategy
from backtesting.lib import crossover
from optimization_system.core.strategies_bt import EMACrossStrategy

print("="*80)
print("ТЕСТ 90 ДНЕЙ - БЕЗ ФИЛЬТРОВ")
print("="*80)

# Загружаем данные
df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# Берем ровно 90 дней
test_df = df.loc['2023-10-16':'2024-02-20'].copy()

print(f"Период: {test_df.index.min()} to {test_df.index.max()}")
print(f"Дней: {len(test_df)}")

# Создаем стратегию напрямую
class TestStrategy(Strategy):
    fast = 10
    slow = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        # ПРАВИЛЬНАЯ реализация - обертываем в pd.Series
        self.fast_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.fast), adjust=False).mean().values)
        self.slow_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.slow), adjust=False).mean().values)

    def next(self):
        if crossover(self.fast_ma, self.slow_ma):
            self.buy()
            self.tp = self.data.Close * (1 + self.tp_pct)
            self.sl = self.data.Close * (1 - self.sl_pct)

        elif crossover(self.slow_ma, self.fast_ma):
            self.position.close()
            self.sell()
            self.tp = self.data.Close * (1 - self.tp_pct)
            self.sl = self.data.Close * (1 + self.sl_pct)

# Запускаем бэктест
print(f"\nЗапуск бэктеста...")

try:
    bt = Backtest(test_df, TestStrategy, cash=10000, commission=0.0005, exclusive_orders=True)
    stats = bt.run()

    print(f"\n✅ БЭКТЕСТ ЗАВЕРШЕН!")
    print(f"\nРезультаты:")
    print(f"  Return: {stats['Return [%]']:.2f}%")
    print(f"  Sharpe: {stats['Sharpe Ratio']:.2f}")
    print(f"  Win Rate: {stats['Win Rate [%]']:.2f}%")
    print(f"  Trades: {stats['# Trades']}")
    print(f"  Max Drawdown: {stats['Max. Drawdown [%]']:.2f}%")

    if stats['# Trades'] > 0:
        print(f"\nСделки есть! Фильтры в BacktestEngineBT слишком строгие для 90 дней.")

except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*80)
