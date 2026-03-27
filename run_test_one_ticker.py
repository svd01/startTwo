#!/usr/bin/env python3
"""
ТЕСТ ОПТИМИЗАЦИИ НА ОДНОМ ТИКЕРЕ
================================
"""

import sys
from pathlib import Path
import pandas as pd
import yaml

# Добавляем путь к проекту
sys.path.insert(0, str(Path(__file__).parent))

from optimization_system.core.optimizer import StrategyOptimizer

print("="*80)
print("ТЕСТ ОПТИМИЗАЦИИ - ОДИН ТИКЕР SBER")
print("="*80)

# Загружаем конфиг
with open('config_test_one_ticker.yaml') as f:
    config = yaml.safe_load(f)

print(f"\nКонфигурация:")
print(f"  Тикер: SBER")
print(f"  Период: {config['train_period']} to {config['test_period']}")
print(f"  Walk-forward: train={config['wf_configs']['test_ticker']['train_days']} days, test={config['wf_configs']['test_ticker']['test_days']} days")
print(f"  Стратегий: {len(config['strategies'])}")

# Загружаем данные SBER
print("\n" + "="*80)
print("ЗАГРУЗКА ДАННЫХ")
print("="*80)

df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')

# Переименуем колонки для backtesting.py (требует Capitalized)
df = df.rename(columns={
    'open': 'Open',
    'high': 'High',
    'low': 'Low',
    'close': 'Close',
    'volume': 'Volume'
})

# Фильтруем по периоду
from_date = pd.to_datetime(config['train_period'])
to_date = pd.to_datetime(config['test_period'])
df = df[(df.index >= from_date) & (df.index <= to_date)]

print(f"✅ Загружено {len(df)} дней данных")
print(f"   Период: {df.index.min()} to {df.index.max()}")

# Проверяем колонки
print(f"\nКолонки: {list(df.columns)}")

# Инициализируем оптимизатор
print("\n" + "="*80)
print("ИНИЦИАЛИЗАЦИЯ ОПТИМИЗАТОРА")
print("="*80)

optimizer = StrategyOptimizer(config)

# Генерируем комбинации параметров
print("\n" + "="*80)
print("ГЕНЕРАЦИЯ ПАРАМЕТРОВ")
print("="*80)

combinations = optimizer.generate_parameter_combinations('SBER')
print(f"✅ Всего комбинаций: {len(combinations):,}")

# Показываем пример
print(f"\nПримеры комбинаций:")
for i, comb in enumerate(combinations[:3], 1):
    print(f"  {i}. {comb}")

# Запускаем оптимизацию
print("\n" + "="*80)
print("ЗАПУСК ОПТИМИЗАЦИИ")
print("="*80)
print(f"Это может занять время...")

results = optimizer.optimize_ticker('SBER', df)

# Результаты
print("\n" + "="*80)
print("РЕЗУЛЬТАТЫ")
print("="*80)

if results:
    print(f"\n✅ Всего результатов: {len(results)}")

    # Сортируем по score
    sorted_results = sorted(results, key=lambda x: x.get('score', 0), reverse=True)

    print(f"\nТОП-10:")
    for i, r in enumerate(sorted_results[:10], 1):
        result = r['result']
        config = r['config']
        print(f"\n  {i}. {config['strategy']}")
        print(f"     Параметры: fast={config.get('fast', 'N/A')}, slow={config.get('slow', 'N/A')}, tp={config['tp']:.3f}, ts={config['ts']:.3f}")
        print(f"     Sharpe: {result['sharpe']:.2f}")
        print(f"     Return: {result['total_return']:.2%}")
        print(f"     Win Rate: {result['win_rate']:.2%}")
        print(f"     Trades: {result['total_trades']}")
        print(f"     Regime: {r['regime']}")

    print(f"\n✅ ТЕСТ ПРОЙДЕН УСПЕШНО!")
    print(f"   Получено {len(results)} рабочих стратегий")
else:
    print("\n❌ Нет результатов - возможно фильтры слишком строгие")

print("\n" + "="*80)
