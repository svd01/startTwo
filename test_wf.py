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

# Проверка walk-forward конфигурации
wf_config = config.get('wf_configs', {}).get('rolling', {})
print(f"\nWalk-forward конфигурация:")
print(f"  train_days: {wf_config.get('train_days')}")
print(f"  test_days: {wf_config.get('test_days')}")
print(f"  n_periods: {wf_config.get('n_periods')}")

# Тест walk-forward
backtest = BacktestEngineBT({})

test_config = {
    'strategy': 'ema_long',
    'fast': 10,
    'slow': 30,
    'tp': 0.04,
    'ts': 0.02
}

optimizer = StrategyOptimizer(config)

# Генерация периодов
periods = optimizer.wf_validator._generate_periods(df)
print(f"\nСгенерировано периодов: {len(periods)}")
for i, p in enumerate(periods):
    print(f"  Period {i}: train {p['train_start']} to {p['train_end']} ({len(p['train'])} days)")
    print(f"            test {p['test_start']} to {p['test_end']} ({len(p['test'])} days)")

# Запуск walk-forward
print(f"\nЗапуск walk-forward...")
wf_result = optimizer.wf_validator.run_walk_forward(df, 'ema_long', test_config, backtest)

if wf_result:
    print(f"✅ Walk-forward успешен!")
else:
    print(f"❌ Walk-forward вернул None")
    print(f"Возможные причины:")
    print(f"  1. Нет сделок в тестовом периоде")
    print(f"  2. Все периоды отфильтрованы")
    print(f"  3. Ошибка в аггрегации результатов")
