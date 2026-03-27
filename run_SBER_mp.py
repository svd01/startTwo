#!/usr/bin/env python3
"""
ОПТИМИЗАЦИЯ SBER - 8 ЯДЕР С MULTIPROCESSING
===========================================
"""

import sys
from pathlib import Path
import pandas as pd
import yaml
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent))

if __name__ == '__main__':
    from optimization_system.core.optimizer import StrategyOptimizer

    print("="*80)
    print("ОПТИМИЗАЦИЯ SBER - 8 ЯДЕР - ПОЛНЫЕ ПАРАМЕТРЫ")
    print("="*80)

    # Загружаем конфиг
    with open('config_test_one_ticker.yaml') as f:
        config = yaml.safe_load(f)

    print(f"\nПараметры:")
    print(f"  Тикер: SBER")
    print(f"  Комбинаций: ~1,189,485")
    print(f"  Ядер: 8")
    print(f"  Walk-forward: train=200 дней, test=180 дней, 1 период")

    # Загружаем данные
    df = pd.read_csv('data/historical/SBER.csv')
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date')
    df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

    from_date = pd.to_datetime(config['train_period'])
    to_date = pd.to_datetime(config['test_period'])
    df = df[(df.index >= from_date) & (df.index <= to_date)]

    print(f"\nДанных: {len(df)} дней")

    # Инициализируем
    optimizer = StrategyOptimizer(config)

    # РАССЧЕТ ВРЕМЕНИ
    total_combinations = 1_189_485
    seconds_per_test = 3  # Консервативная оценка
    total_seconds = total_combinations * seconds_per_test
    with_8_cores = total_seconds / 8

    hours = with_8_cores / 3600
    days = hours / 24

    print(f"\nПРОГНОЗ ВРЕМЕНИ:")
    print(f"  Без параллелизации: {total_seconds / 3600:.1f} часов ({days:.1f} дней)")
    print(f"  На 8 ядрах: {hours:.1f} часов ({days:.1f} дней)")

    start_time = datetime.now()
    estimated_end = start_time + timedelta(hours=hours)

    print(f"  Начало: {start_time.strftime('%H:%M:%S')}")
    print(f"  Ожидаемое завершение: {estimated_end.strftime('%H:%M:%S')} ({estimated_end.strftime('%d %b %H:%M')})")

    # Запускаем оптимизации
    print(f"\n{'='*80}")
    print(f"ЗАПУСК ОПУСКА - {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*80}\n")

    results = optimizer.optimize_ticker('SBER', df)

    # Финальный статус
    print(f"\n{'='*80}")
    print(f"ФИНАЛЬНЫЙ СТАТУС - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*80}")

    if results:
        print(f"\n✅ УСПЕХ! Получено {len(results)} результатов")

        # ТОП-20
        sorted_results = sorted(results, key=lambda x: x.get('score', 0), reverse=True)

        print(f"\nТОП-20 СТРАТЕГИЙ:")
        for i, r in enumerate(sorted_results[:20], 1):
            result = r['result']
            config_data = r['config']

            print(f"\n{i}. {config_data['strategy']}")
            print(f"   Параметры: fast={config_data.get('fast', 'N/A')}, slow={config_data.get('slow', 'N/A')}, tp={config_data['tp']:.3f}, ts={config_data['ts']:.3f}")
            print(f"   Sharpe: {result['sharpe']:.2f}")
            print(f"   Return: {result['total_return']:.2%}")
            print(f"   Win Rate: {result['win_rate']:.2%}")
            print(f"   Trades: {result['total_trades']}")
            print(f"   Regime: {r['regime']}")
            print(f"   Score: {r['score']:.3f}")

        # Статистика по типам
        long_res = [r for r in results if 'long' in r['config']['strategy']]
        short_res = [r for r in results if 'short' in r['config']['strategy']]

        print(f"\nСТАТИСТИКА:")
        print(f"  Всего: {len(results)}")
        print(f"  Long: {len(long_res)}")
        print(f"  Short: {len(short_res)}")

        regimes = {}
        for r in results:
            regime = r['regime']
            regimes[regime] = regimes.get(regime, 0) + 1
        print(f"  Regimes: {regimes}")
    else:
        print(f"\n❌ Нет результатов")
        print(f"   Возможно все комбинации не прошли фильтры")

    # Время выполнения
    total_elapsed = (datetime.now() - start_time).total_seconds()
    print(f"\n⏱️ Выполнено за: {total_elapsed/3600:.2f} часов")

    print(f"\n{'='*80}")
