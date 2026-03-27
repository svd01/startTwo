#!/usr/bin/env python3
"""
ТЕСТ ОПТИМИЗАЦИИ С УЛУЧШЕННЫМИ ПАРАМЕТРАМИ
==========================================
"""

import sys
from pathlib import Path
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).parent))

from optimization_system.core.optimizer import StrategyOptimizer

print("="*80)
print("ТЕСТ ОПТИМИЗАЦИИ - SBER (УЛУЧШЕННЫЕ ПАРАМЕТРЫ)")
print("="*80)

# Загружаем конфиг
with open('config_test_one_ticker.yaml') as f:
    config = yaml.safe_load(f)

print(f"\nКонфигурация:")
print(f"  Тикер: SBER")
print(f"  Период: {config['train_period']} to {config['test_period']}")
print(f"  Walk-forward:")
print(f"    train_days: {config['wf_configs']['rolling']['train_days']}")
print(f"    test_days: {config['wf_configs']['rolling']['test_days']} (УВЕЛИЧЕНО для качества)")
print(f"    n_periods: {config['wf_configs']['rolling']['n_periods']} (СНИЖЕНО)")

# Загружаем данные
print("\n" + "="*80)
print("ЗАГРУЗКА ДАННЫХ")
print("="*80)

df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')

# Переименуем колонки для backtesting.py
df = df.rename(columns={
    'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'
})

# Фильтруем по периоду
from_date = pd.to_datetime(config['train_period'])
to_date = pd.to_datetime(config['test_period'])
df = df[(df.index >= from_date) & (df.index <= to_date)]

print(f"✅ Загружено {len(df)} дней данных")
print(f"   Период: {df.index.min()} to {df.index.max()}")

# Инициализируем оптимизатор
print("\n" + "="*80)
print("ИНИЦИАЛИЗАЦИЯ")
print("="*80)

optimizer = StrategyOptimizer(config)

# Генерируем комбинации
combinations = optimizer.generate_parameter_combinations('SBER')
print(f"✅ Всего комбинаций: {len(combinations):,}")

# Запускаем оптимизацию
print("\n" + "="*80)
print("ЗАПУСК ОПТИМИЗАЦИИ")
print("="*80)
print(f"Время: примерно 2-5 минут на {len(combinations):,} комбинаций")

results = optimizer.optimize_ticker('SBER', df)

# Результаты
print("\n" + "="*80)
print("РЕЗУЛЬТАТЫ")
print("="*80)

if results:
    print(f"\n✅ УСПЕХ! Получено {len(results)} результатов")

    # Сортируем
    sorted_results = sorted(results, key=lambda x: x.get('score', 0), reverse=True)

    print(f"\nТОП-20:")
    for i, r in enumerate(sorted_results[:20], 1):
        result = r['result']
        config_data = r['config']

        print(f"\n  {i}. {config_data['strategy']}")
        print(f"     Параметры: fast={config_data.get('fast', 'N/A')}, slow={config_data.get('slow', 'N/A')}, tp={config_data['tp']:.3f}, ts={config_data['ts']:.3f}")
        print(f"     Sharpe: {result['sharpe']:.2f}")
        print(f"     Return: {result['total_return']:.2%}")
        print(f"     Win Rate: {result['win_rate']:.2%}")
        print(f"     Trades: {result['total_trades']}")
        print(f"     Regime: {r['regime']}")
        print(f"     Score: {r['score']:.3f}")

    # Статистика
    print(f"\nСТАТИСТИКА:")
    long_strategies = [r for r in results if 'long' in r['config']['strategy']]
    short_strategies = [r for r in results if 'short' in r['config']['strategy']]

    print(f"  Long стратегий: {len(long_strategies)}")
    print(f"  Short стратегий: {len(short_strategies)}")

    regimes = {}
    for r in results:
        regime = r['regime']
        regimes[regime] = regimes.get(regime, 0) + 1

    print(f"  По regimes: {regimes}")

    print(f"\n✅ ТЕСТ ПРОЙДЕН!")

else:
    print("\n❌ Нет результатов")
    print("   Возможные причины:")
    print("   1. Фильтры слишком строгие")
    print("   2. Характер данных не подходит для стратегий")
    print("   3. Ошибка в коде")

print("\n" + "="*80)
