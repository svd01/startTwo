#!/usr/bin/env python3
"""
ДИАГНОСТИКА ФИЛЬТРОВ
===================
"""
import pandas as pd
import yaml
import sys
sys.path.insert(0, '.')

from optimization_system.core.optimizer import StrategyOptimizer
from optimization_system.core.backtest_bt import BacktestEngineBT

print("="*80)
print("ДИАГНОСТИКА ФИЛЬТРОВ")
print("="*80)

# Загрузка
with open('config_test_one_ticker.yaml') as f:
    config = yaml.safe_load(f)

df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

from_date = pd.to_datetime(config['train_period'])
to_date = pd.to_datetime(config['test_period'])
df = df[(df.index >= from_date) & (df.index <= to_date)]

print(f"\nДанные: {len(df)} дней")

# Фильтры
filters = config.get('filters', {}).get('level_0', {})
print(f"\nФильтры:")
print(f"  min_trades: {filters.get('min_trades', 10)}")
print(f"  min_sharpe: {filters.get('min_sharpe', 0.2)}")
print(f"  min_wr: {filters.get('min_wr', 0.35)}")

# Backtest без walk-forward
print(f"\n" + "="*80)
print("ТЕСТ 1: Бэктест БЕЗ walk-forward")
print("="*80)

backtest = BacktestEngineBT({})

test_config = {
    'strategy': 'ema_long',
    'fast': 10,
    'slow': 30,
    'tp': 0.04,
    'ts': 0.02
}

result = backtest.run(df, 'ema_long', test_config)

if result:
    print(f"✅ Бэктест успешен:")
    print(f"  Trades: {result['total_trades']}")
    print(f"  Sharpe: {result['sharpe']:.2f}")
    print(f"  Win Rate: {result['win_rate']:.2%}")
    print(f"  Return: {result.get('return', 0):.2%}")

    # Проверка фильтров
    print(f"\n  Проверка фильтров:")
    print(f"    min_trades ({result['total_trades']} >= {filters['min_trades']}): {result['total_trades'] >= filters['min_trades']}")
    print(f"    min_sharpe ({result['sharpe']:.2f} >= {filters['min_sharpe']}): {result['sharpe'] >= filters['min_sharpe']}")
    print(f"    min_wr ({result['win_rate']:.2f} >= {filters['min_wr']}): {result['win_rate'] >= filters['min_wr']}")

    passed = all([
        result['total_trades'] >= filters['min_trades'],
        result['sharpe'] >= filters['min_sharpe'],
        result['win_rate'] >= filters['min_wr']
    ])
    print(f"\n  Прошёл фильтры: {passed}")
else:
    print("❌ Бэктест вернул None")

# Тест с walk-forward
print(f"\n" + "="*80)
print("ТЕСТ 2: Walk-forward")
print("="*80)

optimizer = StrategyOptimizer(config)
wf_result = optimizer.wf_validator.run_walk_forward(df, 'ema_long', test_config, backtest)

if wf_result:
    print(f"✅ Walk-forward успешен:")
    print(f"  Trades: {wf_result.get('total_trades', 0)}")
    print(f"  Sharpe: {wf_result.get('sharpe', 0):.2f}")
    print(f"  Win Rate: {wf_result.get('win_rate', 0):.2%}")
else:
    print("❌ Walk-forward вернул None")
    print("\nАнализ проблемы:")

    # Проверка периодов
    periods = optimizer.wf_validator._generate_periods(df)
    print(f"  Сгенерировано периодов: {len(periods)}")

    for i, p in enumerate(periods):
        print(f"\n  Period {i}:")
        print(f"    Train: {p['train_start']} to {p['train_end']} ({len(p['train'])} days)")
        print(f"    Test: {p['test_start']} to {p['test_end']} ({len(p['test'])} days)")

        # Тест бэктеста на тестовом периоде
        test_config_mod = test_config.copy()
        test_result = backtest.run(p['test'], 'ema_long', test_config_mod)

        if test_result:
            print(f"    ✅ Бэктест на тестовом периоде: {test_result['total_trades']} trades")
        else:
            print(f"    ❌ Бэктест на тестовом периоде: None")

print(f"\n" + "="*80)
