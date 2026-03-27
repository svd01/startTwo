#!/usr/bin/env python3.10
"""
Test backtesting.py - working version
"""

from backtesting import Backtest, Strategy
from backtesting.lib import crossover
import pandas as pd

# Load data
df = pd.read_csv('/Users/svd/startOne/data/historical/SBER.csv')
df = df.rename(columns={
    'date': 'date',
    'open': 'Open',
    'high': 'High',
    'low': 'Low',
    'close': 'Close',
    'volume': 'Volume'
})
df['date'] = pd.to_datetime(df['date'])
df = df[df['date'] >= '2024-01-01']
df = df.set_index('date')

print(f"Data shape: {df.shape}")
print(f"Columns: {df.columns.tolist()}")

# Define strategy OUTSIDE of any function
class TestStrategy(Strategy):
    fast = 10
    slow = 30

    def init(self):
        self.fast_ma = self.I(lambda x: x.rolling(self.fast).mean())
        self.slow_ma = self.I(lambda x: x.rolling(self.slow).mean())

    def next(self):
        if crossover(self.fast_ma, self.slow_ma):
            self.buy(size=0.95)

# Run
print("Running backtest...")
bt = Backtest(TestStrategy, df, cash=10000, commission=0.0005)
stats = bt.run()
print(f"✅ SUCCESS! Trades: {stats['# Trades']}, Return: {stats['Return [%]']:.2f}%")
