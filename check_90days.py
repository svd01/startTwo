#!/usr/bin/env python3
"""
ПРОВЕРКА БЭКТЕСТА НА 90 ДНЯХ
==============================
"""

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))

from optimization_system.core.backtest_bt import BacktestEngineBT

print("="*80)
print("ТЕСТ 90 ДНЕЙ")
print("="*80)

# Загружаем данные
df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# Берем ровно 90 дней (период 1 test)
test_df = df.loc['2023-10-16':'2024-02-20']

print(f"Период: {test_df.index.min()} to {test_df.index.max()}")
print(f"Дней: {len(test_df)}")

# Разные параметры
test_configs = [
    {'strategy': 'ema_long', 'fast': 5, 'slow': 15, 'tp': 0.02, 'ts': 0.01},
    {'strategy': 'ema_long', 'fast': 10, 'slow': 30, 'tp': 0.04, 'ts': 0.02},
    {'strategy': 'ema_long', 'fast': 3, 'slow': 10, 'tp': 0.02, 'ts': 0.01},
]

engine = BacktestEngineBT({})  # Без фильтров

for i, test_config in enumerate(test_configs, 1):
    print(f"\n{'='*60}")
    print(f"Конфиг {i}: {test_config}")
    print('='*60)

    result = engine.run(test_df, 'ema_long', test_config)

    if result:
        print(f"✅ УСПЕХ!")
        print(f"   Sharpe: {result['sharpe']:.2f}")
        print(f"   Return: {result['return']:.2%}")
        print(f"   Win Rate: {result['win_rate']:.2%}")
        print(f"   Trades: {result['total_trades']}")
        print(f"   Max DD: {result['max_drawdown']:.2%}")
    else:
        print(f"❌ None результат")
        print(f"   Возможно нет сделок или не прошли внутренние фильтры")

# ПРОВЕРЯЕМ ДВИЖЕНИЕ ЦЕНЫ
print(f"\n" + "="*80)
print(f"ДВИЖЕНИЕ ЦЕНЫ ЗА 90 ДНЕЙ")
print("="*80)

print(f"Start: {test_df['Close'].iloc[0]:.2f}")
print(f"End: {test_df['Close'].iloc[-1]:.2f}")
print(f"Change: {(test_df['Close'].iloc[-1] / test_df['Close'].iloc[0] - 1) * 100:.2f}%")
print(f"Max: {test_df['Close'].max():.2f}")
print(f"Min: {test_df['Close'].min():.2f}")

# РАЗНЫЕ EMA
print(f"\n" + "="*80)
print(f"РАСЧЕТ EMA ВРУЧНУЮ")
print("="*80)

for fast, slow in [(5, 15), (10, 30)]:
    ema_fast = test_df['Close'].ewm(span=fast, adjust=False).mean()
    ema_slow = test_df['Close'].ewm(span=slow, adjust=False).mean()

    crossover_up = (ema_fast > ema_slow) & (ema_fast.shift(1) <= ema_slow.shift(1))
    crossover_down = (ema_fast < ema_slow) & (ema_fast.shift(1) >= ema_slow.shift(1))

    print(f"\nEMA({fast},{slow}):")
    print(f"  Crossover UP сигналов: {crossover_up.sum()}")
    print(f"  Crossover DOWN сигналов: {crossover_down.sum()}")
    print(f"  Всего crossover: {crossover_up.sum() + crossover_down.sum()}")

print("\n" + "="*80)
