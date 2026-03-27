#!/usr/bin/env python3
"""
ТЕСТ ОПТИМИЗАЦИИ С ОТЛАДКОЙ
==============================
"""

import sys
from pathlib import Path
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).parent))

from optimization_system.core.optimizer import StrategyOptimizer
from optimization_system.core.backtest_bt import BacktestEngineBT
from optimization_system.core.strategies_bt import *

print("="*80)
print("ОТЛАДКА - SBER")
print("="*80)

# Загружаем конфиг
with open('config_test_one_ticker.yaml') as f:
    config = yaml.safe_load(f)

# СНИЖАЕМ ФИЛЬТРЫ ДЛЯ ТЕСТА
config['filters']['level_0']['min_trades'] = 5
config['filters']['level_0']['min_sharpe'] = -1.0  # Отключаем
config['filters']['level_0']['min_wr'] = 0.0       # Отключаем

print(f"Фильтры СНИЖЕНЫ для теста:")
print(f"  min_trades: 5")
print(f"  min_sharpe: -1.0 (отключен)")
print(f"  min_wr: 0.0 (отключен)")

# Загружаем данные
df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')

# Переименуем колонки
df = df.rename(columns={
    'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'
})

# Фильтруем
from_date = pd.to_datetime(config['train_period'])
to_date = pd.to_datetime(config['test_period'])
df = df[(df.index >= from_date) & (df.index <= to_date)]

print(f"\nДанные: {len(df)} дней")

# Инициализируем
optimizer = StrategyOptimizer(config)
backtest = BacktestEngineBT(config.get('filters', {}))

# ТЕСТИРУЕМ ОДНУ СТРАТЕГИЮ ВРУЧНУЮ
print("\n" + "="*80)
print("ТЕСТ ОДНОЙ СТРАТЕГИИ ВРУЧНУЮ")
print("="*80)

test_config = {
    'strategy': 'ema_long',
    'fast': 10,
    'slow': 30,
    'tp': 0.04,
    'ts': 0.02
}

print(f"Конфиг: {test_config}")

# Создаем стратегию
strategy = EMACrossStrategy()
strategy.fast = test_config['fast']
strategy.slow = test_config['slow']
strategy.tp_pct = test_config['tp']
strategy.sl_pct = test_config['ts']

print(f"Стратегия создана: {strategy}")

# Запускаем бэктест
print("\nЗапускаю бэктест...")

try:
    from backtesting import Backtest
    bt = Backtest(df, strategy, cash=10000, commission=0.0005)
    stats = bt.run()

    print(f"\n✅ Бэктест завершен!")
    print(f"   Return: {stats['Return (%)']:.2f}%")
    print(f"   Sharpe: {stats['Sharpe Ratio']:.2f}")
    print(f"   Trades: {stats['# Trades']}")
    print(f"   Win Rate: {stats['Win Rate (%)']:.2f}%")

except Exception as e:
    print(f"\n❌ Ошибка бэктеста: {e}")
    import traceback
    traceback.print_exc()

# ТЕСТИРУЕМ WALK-FORWARD
print("\n" + "="*80)
print("ТЕСТ WALK-FORWARD")
print("="*80)

from optimization_system.core.walkforward import WalkForwardValidator

wf_validator = WalkForwardValidator(config)
wf_config = config['wf_configs']['test_ticker']

print(f"WF Config: train={wf_config['train_days']}, test={wf_config['test_days']}, periods={wf_config['n_periods']}")
print(f"Длина данных: {len(df)} дней")

try:
    result = wf_validator.run_walk_forward(df, 'ema_long', test_config, backtest)

    if result:
        print(f"\n✅ Walk-forward завершен!")
        print(f"   Результат: {result}")
    else:
        print(f"\n❌ Walk-forward вернул None")

except Exception as e:
    print(f"\n❌ Ошибка walk-forward: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*80)
