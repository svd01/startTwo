#!/usr/bin/env python3
"""
ПРОСТОЙ ТЕСТ БЭКТЕСТА
=======================
"""

import sys
from pathlib import Path
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).parent))

from optimization_system.core.backtest_bt import BacktestEngineBT

print("="*80)
print("ТЕСТ БЭКТЕСТА - SBER")
print("="*80)

# Загружаем данные
df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')

# Переименуем колонки
df = df.rename(columns={
    'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'
})

# Фильтруем за 2023-2025
from_date = pd.to_datetime('2023-01-01')
to_date = pd.to_datetime('2025-12-31')
df = df[(df.index >= from_date) & (df.index <= to_date)]

print(f"Данные: {len(df)} дней")
print(f"Колонки: {list(df.columns)}")

# Создаем backtest engine
engine = BacktestEngineBT({'filters': {'level_0': {}}})

# ТЕСТ 1: Простой бэктест EMA
print("\n" + "="*80)
print("ТЕСТ 1: EMA Crossover")
print("="*80)

test_params = {
    'strategy': 'ema_long',
    'fast': 10,
    'slow': 30,
    'tp': 0.04,
    'ts': 0.02
}

print(f"Параметры: {test_params}")

result = engine.run(df, 'ema_long', test_params)

if result:
    print(f"\n✅ УСПЕХ!")
    print(f"   Sharpe: {result['sharpe']:.2f}")
    print(f"   Return: {result['return']:.2%}")
    print(f"   Win Rate: {result['win_rate']:.2%}")
    print(f"   Trades: {result['total_trades']}")
    print(f"   Max Drawdown: {result['max_drawdown']:.2%}")
else:
    print(f"\n❌ None результат")

# ТЕСТ 2: Другая стратегия
print("\n" + "="*80)
print("ТЕСТ 2: SMA Crossover")
print("="*80)

test_params2 = {
    'strategy': 'sma_long',
    'fast': 10,
    'slow': 30,
    'tp': 0.04,
    'ts': 0.02
}

result2 = engine.run(df, 'sma_long', test_params2)

if result2:
    print(f"\n✅ УСПЕХ!")
    print(f"   Sharpe: {result2['sharpe']:.2f}")
    print(f"   Return: {result2['return']:.2%}")
    print(f"   Win Rate: {result2['win_rate']:.2%}")
    print(f"   Trades: {result2['total_trades']}")
else:
    print(f"\n❌ None результат")

# ТЕСТ 3: Walk-forward
print("\n" + "="*80)
print("ТЕСТ 3: Walk-Forward Validation")
print("="*80)

from optimization_system.core.walkforward import WalkForwardValidator

config = {
    'wf_configs': {
        'rolling': {  # Имя должно быть 'rolling' для WalkForwardValidator
            'train_days': 200,
            'test_days': 90,
            'oos_days': 0,
            'n_periods': 2
        }
    }
}

wf_validator = WalkForwardValidator(config)

try:
    wf_result = wf_validator.run_walk_forward(df, 'ema_long', test_params, engine)

    if wf_result:
        print(f"\n✅ Walk-forward УСПЕШЕН!")
        print(f"   Sharpe: {wf_result['sharpe']:.2f}")
        print(f"   Return: {wf_result['return']:.2%}")
        print(f"   Win Rate: {wf_result['win_rate']:.2%}")
        print(f"   Trades: {wf_result['total_trades']}")
        print(f"   Periods: {wf_result['n_periods']}")
    else:
        print(f"\n❌ Walk-forward вернул None")

except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*80)
