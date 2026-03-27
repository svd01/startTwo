#!/usr/bin/env python3
import pandas as pd
import yaml
import sys
sys.path.insert(0, '.')

# Импортируем напрямую из backtesting
from backtesting import Backtest, Strategy
from backtesting.lib import crossover

# Загрузка данных
df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# Тестовый период (из walk-forward)
test_df = df.loc['2023-10-16':'2024-07-01'].copy()

print(f"Тестовый период: {test_df.index.min()} to {test_df.index.max()}")
print(f"Дней: {len(test_df)}")

# Стратегия
class EMAStrategy(Strategy):
    fast = 10
    slow = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.fast_ma = self.I(lambda x: pd.Series(x['Close']).ewm(span=int(self.fast), adjust=False).mean().values)
        self.slow_ma = self.I(lambda x: pd.Series(x['Close']).ewm(span=int(self.slow), adjust=False).mean().values)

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

# Запуск
bt = Backtest(test_df, EMAStrategy, cash=10000, commission=0.0005, exclusive_orders=True)
stats = bt.run()

print(f"\nРезультаты:")
print(f"  Trades: {stats['# Trades']}")
print(f"  Return: {stats['Return [%]']:.2f}%")
print(f"  Sharpe: {stats['Sharpe Ratio']:.2f}")
print(f"  Win Rate: {stats['Win Rate [%]']:.2f}%")

if stats['# Trades'] > 0:
    print(f"\n✅ Есть сделки! Walk-forward должен работать.")
else:
    print(f"\n❌ Нет сделок! Это проблема walk-forward.")
