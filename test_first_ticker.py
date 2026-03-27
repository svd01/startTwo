#!/usr/bin/env python3
"""
Детальный тест первого тикера с проверкой множества комбинаций
6-CORE PARALLEL VERSION
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path('/Users/svd/startTwo')))
sys.path.insert(0, str(Path('/Users/svd/startTwo/optimization_system')))

import pandas as pd
import yaml
import multiprocessing
from multiprocessing import Pool
from core.optimizer import StrategyOptimizer
from core.backtest_bt import BacktestEngineBT

# Set multiprocessing method
try:
    multiprocessing.set_start_method('fork')
except RuntimeError:
    pass

# Load config
with open('/Users/svd/startTwo/config.yaml', 'r') as f:
    config = yaml.safe_load(f)

def process_chunk(args):
    """Worker function"""
    chunk, ticker, df_dict, config = args

    # Reconstruct DataFrame
    df = pd.DataFrame(df_dict['data'], index=pd.to_datetime(df_dict['index']))
    df.index.name = 'date'

    # Create engine
    backtest_engine = BacktestEngineBT(config)

    results = []
    passed_count = 0
    failed_count = 0

    for combo in chunk:
        strategy_name = combo['strategy']
        params = combo.copy()
        params.pop('strategy', None)

        result = backtest_engine.run(df, strategy_name, params)

        if result:
            passed_count += 1
            results.append({
                'strategy': strategy_name,
                'params': params,
                'sharpe': result['sharpe'],
                'return': result['return'],
                'win_rate': result['win_rate'],
                'trades': result['total_trades']
            })
        else:
            failed_count += 1

    return results, passed_count, failed_count

# Main
if __name__ == '__main__':
    # Load first ticker data
    ticker = "AFLT"
    data_dir = Path("/Users/svd/startOne/data/historical")
    data_file = data_dir / f"{ticker}.csv"

    df = pd.read_csv(data_file, index_col='date', parse_dates=True)
    df = df.rename(columns={
        'open': 'Open', 'high': 'High', 'low': 'Low',
        'close': 'Close', 'volume': 'Volume'
    })

    print(f"{'='*80}")
    print(f"ТЕСТИРУЮ ПЕРВЫЙ ТИКЕР: {ticker} (6-CORE PARALLEL)")
    print(f"{'='*80}")
    print(f"Data: {len(df)} candles from {df.index.min()} to {df.index.max()}")

    # Create optimizer
    optimizer = StrategyOptimizer(config)

    # Get parameter combinations
    print(f"\nГенерирую комбинации параметров...")
    all_combinations = optimizer.generate_parameter_combinations(ticker)
    print(f"Всего комбинаций: {len(all_combinations):,}")

    # Prepare DataFrame for multiprocessing (convert to dict)
    df_dict = {
        'data': df.to_dict('list'),
        'index': df.index.astype(str).tolist()
    }

    # Split into chunks for 6 workers
    n_workers = 6
    chunk_size = (len(all_combinations) + n_workers - 1) // n_workers
    chunks = [all_combinations[i:i+chunk_size] for i in range(0, len(all_combinations), chunk_size)]

    print(f"Workers: {n_workers}")
    print(f"Chunks: {len(chunks)}")
    print(f"Chunk size: ~{chunk_size:,}")

    # Prepare args
    args_list = [(chunk, ticker, df_dict, config) for chunk in chunks]

    # Run parallel
    print(f"\n{'='*80}")
    print(f"ЗАПУСК ТЕСТОВ (6 cores)")
    print(f"{'='*80}")

    all_results = []
    total_passed = 0
    total_failed = 0

    with Pool(n_workers) as pool:
        chunk_results = pool.map(process_chunk, args_list)

        for results, passed, failed in chunk_results:
            all_results.extend(results)
            total_passed += passed
            total_failed += failed

    print(f"\n{'='*80}")
    print(f"РЕЗУЛЬТАТЫ ТЕСТА")
    print(f"{'='*80}")
    print(f"Всего протестировано: {len(all_combinations):,}")
    print(f"✅ Passed: {total_passed} ({100*total_passed/len(all_combinations):.2f}%)")
    print(f"❌ Failed: {total_failed} ({100*total_failed/len(all_combinations):.2f}%)")

    if all_results:
        # Сортируем по Sharpe
        results_sorted = sorted(all_results, key=lambda x: x['sharpe'], reverse=True)

        print(f"\n{'='*80}")
        print(f"ТОП-20 РЕЗУЛЬТАТОВ (по Sharpe)")
        print(f"{'='*80}")

        for i, r in enumerate(results_sorted[:20], 1):
            print(f"\n#{i}")
            print(f"  Strategy: {r['strategy']}")
            print(f"  Sharpe: {r['sharpe']:.3f}")
            print(f"  Return: {r['return']*100:.1f}%")
            print(f"  Win Rate: {r['win_rate']*100:.1f}%")
            print(f"  Trades: {r['trades']}")
            print(f"  Params: {r['params']}")

        # Проверяем старые критерии (Sharpe > 0.8, WR > 50%)
        old_criteria_results = [r for r in all_results if r['sharpe'] > 0.8 and r['win_rate'] > 0.5]

        print(f"\n{'='*80}")
        print(f"ПРОВЕРКА СТАРЫХ КРИТЕРИЕВ (Sharpe > 0.8, WR > 50%)")
        print(f"{'='*80}")
        print(f"Результатов под старые критерии: {len(old_criteria_results)}")

        if old_criteria_results:
            print(f"\n✅ ЕСТЬ РЕЗУЛЬТАТЫ ПОД СТАРЫЕ КРИТЕРИИ!")
            print(f"Можно возвращать фильтры:")
            print(f"  min_sharpe: 0.8")
            print(f"  min_wr: 0.50")

            old_criteria_sorted = sorted(old_criteria_results, key=lambda x: x['sharpe'], reverse=True)
            for i, r in enumerate(old_criteria_sorted[:5], 1):
                print(f"\n#{i}")
                print(f"  Strategy: {r['strategy']}")
                print(f"  Sharpe: {r['sharpe']:.3f}")
                print(f"  Return: {r['return']*100:.1f}%")
                print(f"  Win Rate: {r['win_rate']*100:.1f}%")
                print(f"  Trades: {r['trades']}")
        else:
            print(f"\n❌ НЕТ результатов под старые критерии")
            print(f"Оставляем пониженные фильтры:")
            print(f"  min_sharpe: 0.2")
            print(f"  min_wr: 0.35")

    else:
        print(f"\n❌ НЕТ PASSED РЕЗУЛЬТАТОВ!")
        print(f"Все комбинации отфильтрованы.")

    print(f"\n{'='*80}")
    print(f"ТЕСТ ЗАВЕРШЕН")
    print(f"{'='*80}")
