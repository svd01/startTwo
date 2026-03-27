#!/usr/bin/env python3
import pandas as pd
import yaml
import sys
sys.path.insert(0, '.')

from optimization_system.core.optimizer import StrategyOptimizer
from optimization_system.core.backtest_bt import BacktestEngineBT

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

print(f"Data: {len(df)} дней")

# Тест без фильтров
backtest = BacktestEngineBT({})

# Тестовая конфигурация
test_config = {
    'strategy': 'ema_long',
    'fast': 10,
    'slow': 30,
    'tp': 0.04,
    'ts': 0.02
}

print(f"\nТестовый бэктест:")
result = backtest.run(df, 'ema_long', test_config)

if result:
    print(f"✅ Бэктест успешен:")
    print(f"  Trades: {result['total_trades']}")
    print(f"  Sharpe: {result['sharpe']}")
    print(f"  Win Rate: {result['win_rate']}")
    print(f"  Return: {result['total_return']}")
else:
    print("❌ Бэктест вернул None")

# Тест walk-forward
print(f"\nТест walk-forward:")
optimizer = StrategyOptimizer(config)
wf_result = optimizer.wf_validator.run_walk_forward(df, 'ema_long', test_config, backtest)

if wf_result:
    print(f"✅ Walk-forward успешен:")
    print(f"  Trades: {wf_result.get('total_trades', 0)}")
    print(f"  Sharpe: {wf_result.get('sharpe', 0)}")
    print(f"  Win Rate: {wf_result.get('win_rate', 0)}")
else:
    print("❌ Walk-forward вернул None")

# Проверка фильтров
print(f"\nПроверка фильтров на walk-forward результате:")
if wf_result:
    filters = config.get('filters', {}).get('level_0', {})
    min_trades = filters.get('min_trades', 10)
    min_sharpe = filters.get('min_sharpe', 0.2)
    min_wr = filters.get('min_wr', 0.35)
    
    print(f"  min_trades ({wf_result.get('total_trades', 0)} >= {min_trades}): {wf_result.get('total_trades', 0) >= min_trades}")
    print(f"  min_sharpe ({wf_result.get('sharpe', 0):.2f} >= {min_sharpe}): {wf_result.get('sharpe', 0) >= min_sharpe}")
    print(f"  min_wr ({wf_result.get('win_rate', 0):.2f} >= {min_wr}): {wf_result.get('win_rate', 0) >= min_wr}")
    
    passed = all([
        wf_result.get('total_trades', 0) >= min_trades,
        wf_result.get('sharpe', 0) >= min_sharpe,
        wf_result.get('win_rate', 0) >= min_wr
    ])
    print(f"\n  Прошел фильтры: {passed}")
