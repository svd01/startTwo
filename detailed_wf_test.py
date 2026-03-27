#!/usr/bin/env python3
"""
ДЕТАЛЬНЫЙ ТЕСТ WALK-FORWARD
============================
"""

import sys
from pathlib import Path
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).parent))

from optimization_system.core.backtest_bt import BacktestEngineBT
from optimization_system.core.walkforward import WalkForwardValidator

print("="*80)
print("ДЕТАЛЬНЫЙ ТЕСТ WALK-FORWARD")
print("="*80)

# Загружаем данные
df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

from_date = pd.to_datetime('2023-01-01')
to_date = pd.to_datetime('2025-12-31')
df = df[(df.index >= from_date) & (df.index <= to_date)]

print(f"Данные: {len(df)} дней")

# Конфиг
config = {
    'wf_configs': {
        'rolling': {
            'train_days': 200,
            'test_days': 90,
            'oos_days': 0,
            'n_periods': 2
        }
    }
}

# Без фильтров для теста
engine = BacktestEngineBT({})

wf_validator = WalkForwardValidator(config)

# Генерируем периоды
print(f"\nГенерация периодов:")
print(f"  train_days: {wf_validator.train_days}")
print(f"  test_days: {wf_validator.test_days}")
print(f"  n_periods: {wf_validator.n_periods}")

periods = wf_validator._generate_periods(df)
print(f"\nСгенерировано {len(periods)} периодов:")

for i, period in enumerate(periods, 1):
    print(f"\n  Период {i}:")
    print(f"    Train: {period['train_start']} to {period['train_end']} ({len(period['train'])} дней)")
    print(f"    Test:  {period['test_start']} to {period['test_end']} ({len(period['test'])} дней)")

# ТЕСТИРУЕМ КАЖДЫЙ ПЕРИОД
test_config = {
    'strategy': 'ema_long',
    'fast': 10,
    'slow': 30,
    'tp': 0.04,
    'ts': 0.02
}

print(f"\n" + "="*80)
print(f"ТЕСТИРОВАНИЕ НА ПЕРИОДАХ")
print(f"Параметры: {test_config}")
print("="*80)

all_results = []

for i, period in enumerate(periods, 1):
    print(f"\nПериод {i}:")

    result = engine.run(period['test'], 'ema_long', test_config)

    if result:
        print(f"  ✅ УСПЕХ!")
        print(f"     Sharpe: {result['sharpe']:.2f}")
        print(f"     Return: {result['return']:.2%}")
        print(f"     Trades: {result['total_trades']}")
        all_results.append(result)
    else:
        print(f"  ❌ None результат")

# Агрегируем
if all_results:
    print(f"\n" + "="*80)
    print(f"АГРЕГАЦИЯ РЕЗУЛЬТАТОВ")
    print("="*80)

    agg = wf_validator._aggregate_results(all_results, test_config)

    print(f"✅ УСПЕХ!")
    print(f"   Sharpe: {agg['sharpe']:.2f}")
    print(f"   Return: {agg['return']:.2%}")
    print(f"   Win Rate: {agg['win_rate']:.2%}")
    print(f"   Trades: {agg['total_trades']}")
    print(f"   Periods: {agg['n_periods']}")
else:
    print(f"\n❌ Нет результатов для агрегации")

print("\n" + "="*80)
