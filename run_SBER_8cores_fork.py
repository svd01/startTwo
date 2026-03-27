#!/usr/bin/env python3
"""
SBER OPTIMIZATION - 8 CORES WITH FORK
======================================
Использует fork method для multiprocessing на macOS
"""

import sys
import os
from pathlib import Path
import multiprocessing
import logging
from datetime import datetime
import yaml
import pandas as pd

# CRITICAL: Use fork instead of spawn for macOS!
try:
    multiprocessing.set_start_method('fork', force=False)
except RuntimeError:
    pass

sys.path.insert(0, str(Path(__file__).parent))

from optimization_system.core.optimizer import StrategyOptimizer


def setup_logging():
    """Настроить логирование"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] [%(process)d] %(message)s',
        handlers=[
            logging.FileHandler('sber_8cores_fork.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def load_config():
    """Загрузить конфиг"""
    with open('config_test_one_ticker.yaml') as f:
        return yaml.safe_load(f)


def load_sber_data():
    """Загрузить данные SBER"""
    df = pd.read_csv('data/historical/SBER.csv')
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date')
    df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

    # Фильтр по периоду
    config = load_config()
    from_date = pd.to_datetime(config['train_period'])
    to_date = pd.to_datetime(config['test_period'])
    df = df[(df.index >= from_date) & (df.index <= to_date)]

    return df


def optimize_chunk(args):
    """
    Оптимизировать чанк комбинаций - функция для worker

    CRITICAL: Все импорты внутри функции для fork!
    """
    chunk, config = args

    # Set multiprocessing method
    import multiprocessing
    import gc

    try:
        multiprocessing.set_start_method('fork', force=True)
    except RuntimeError:
        pass

    gc.disable()  # Disable GC for performance

    try:
        # Импорты внутри worker
        import sys
        from pathlib import Path
        import pandas as pd
        import yaml

        sys.path.insert(0, str(Path('/Users/svd/startTwo')))

        from optimization_system.core.optimizer import StrategyOptimizer

        # Get logger (logging already imported at module level)
        logger = logging.getLogger(__name__)

        # Load data inside worker
        df = pd.read_csv('data/historical/SBER.csv')
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')
        df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

        # Filter by period
        from_date = pd.to_datetime(config['train_period'])
        to_date = pd.to_datetime(config['test_period'])
        df = df[(df.index >= from_date) & (df.index <= to_date)]

        logger.info(f"Worker loaded {len(df)} days of data")

        # Оптимизатор
        optimizer = StrategyOptimizer(config)

        results = []
        tested = 0
        passed = 0

        # Фильтры
        filters_config = config.get('filters', {}).get('level_0', {})
        min_trades = filters_config.get('min_trades', 10)
        min_sharpe = filters_config.get('min_sharpe', 0.8)
        min_wr = filters_config.get('min_wr', 0.60)

        # Обрабатываем комбинации
        for i, config_item in enumerate(chunk):
            tested += 1

            if tested % 1000 == 0:
                gc.collect()  # Force GC every 1000 tests
                logger.info(f"Tested: {tested}/{len(chunk)}, Passed: {passed}")

            strategy_name = config_item['strategy']

            if strategy_name not in optimizer.available_strategies:
                continue

            # Walk-forward
            result = optimizer.wf_validator.run_walk_forward(df, strategy_name, config_item, optimizer.backtest)

            if result is None:
                continue

            # Фильтры
            if result['total_trades'] < min_trades:
                continue
            if result['sharpe'] < min_sharpe:
                continue
            if result['win_rate'] < min_wr:
                continue

            passed += 1

            # Score
            score = optimizer._calculate_score(result)

            # Regime detection
            try:
                from optimization_system.indicators.base import detect_regime
                regime = detect_regime(df)
            except:
                regime = 'unknown'

            results.append({
                'ticker': 'SBER',
                'regime': regime,
                'config': config_item,
                'result': result,
                'score': score,
                'test_date': datetime.now().isoformat()
            })

        logger.info(f"Chunk completed: {tested} tested, {passed} passed, {len(results)} results")

        return results

    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Error in chunk: {e}", exc_info=True)
        return []


def split_combinations(combinations, n_chunks):
    """Разделить комбинации на n_chunks частей"""
    chunk_size = len(combinations) // n_chunks
    chunks = []

    for i in range(n_chunks):
        start = i * chunk_size
        end = start + chunk_size if i < n_chunks - 1 else len(combinations)
        chunks.append(combinations[start:end])

    return chunks


if __name__ == '__main__':
    logger = setup_logging()

    logger.info("="*80)
    logger.info("SBER OPTIMIZATION - 8 CORES WITH FORK METHOD")
    logger.info("="*80)

    # Загрузка
    logger.info("Loading config and data...")
    config = load_config()
    df = load_sber_data()

    logger.info(f"Data loaded: {len(df)} days")

    # Генерация комбинаций
    logger.info("Generating combinations...")
    from optimization_system.core.optimizer import StrategyOptimizer
    optimizer = StrategyOptimizer(config)

    combinations = optimizer.generate_parameter_combinations('SBER')

    logger.info(f"Total combinations: {len(combinations):,}")

    # Shuffle для равномерного распределения стратегий по воркерам
    import random
    random.shuffle(combinations)
    logger.info("Combinations shuffled for even distribution")

    # Разделение на 2 чанков (СТАБИЛЬНАЯ КОНФИГУРАЦИЯ - 4000 tested/run!)
    n_chunks = 2
    chunks = split_combinations(combinations, n_chunks)

    logger.info(f"Split into {n_chunks} chunks:")
    for i, chunk in enumerate(chunks):
        logger.info(f"  Chunk {i+1}: {len(chunk):,} combinations")

    # Подготовка аргументов (без df_data - каждый worker загрузит сам)
    chunk_args = [(chunk, config) for chunk in chunks]

    # Запуск с multiprocessing.Pool
    import multiprocessing
    from multiprocessing import Pool

    start_time = datetime.now()

    logger.info(f"\n{'='*80}")
    logger.info(f"STARTING {n_chunks} WORKERS - {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"{'='*80}\n")

    all_results = []
    completed = 0

    try:
        with Pool(processes=n_chunks) as pool:
            results_iter = pool.imap_unordered(optimize_chunk, chunk_args)

            for results in enumerate(results_iter):
                all_results.extend(results)
                completed += 1

                logger.info(f"✅ Chunk {completed}/{n_chunks} completed: {len(results)}/TOTAL {len(all_results)}")

                # CRITICAL: Save after EACH chunk to prevent data loss!
                import json
                from pathlib import Path
                output_file = Path('results_test') / 'sber_8cores_results.json'
                output_file.parent.mkdir(parents=True, exist_ok=True)

                with open(output_file, 'w') as f:
                    json.dump(all_results, f, indent=2, default=str)

                logger.info(f"💾 Saved checkpoint: {len(all_results)} results")

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")

    # Финальные результаты
    logger.info(f"\n{'='*80}")
    logger.info(f"FINAL RESULTS - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"{'='*80}")

    logger.info(f"Total results: {len(all_results)}")

    if all_results:
        # ТОП-20
        sorted_results = sorted(all_results, key=lambda x: x.get('score', 0), reverse=True)

        logger.info("\nTOP-20 STRATEGIES:")
        for i, r in enumerate(sorted_results[:20], 1):
            result = r['result']
            config_data = r['config']

            logger.info(f"\n{i}. {config_data['strategy']}")
            logger.info(f"   Params: fast={config_data.get('fast', 'N/A')}, slow={config_data.get('slow', 'N/A')}, tp={config_data['tp']:.3f}, ts={config_data['ts']:.3f}")
            logger.info(f"   Sharpe: {result['sharpe']:.2f}")
            logger.info(f"   Return: {result['total_return']:.2%}")
            logger.info(f"   Win Rate: {result['win_rate']:.2%}")
            logger.info(f"   Trades: {result['total_trades']}")
            logger.info(f"   Regime: {r['regime']}")
            logger.info(f"   Score: {r['score']:.3f}")

        # Статистика
        long_res = [r for r in all_results if 'long' in r['config']['strategy']]
        short_res = [r for r in all_results if 'short' in r['config']['strategy']]

        logger.info(f"\nSTATISTICS:")
        logger.info(f"  Total: {len(all_results)}")
        logger.info(f"  Long: {len(long_res)}")
        logger.info(f"  Short: {len(short_res)}")

        # Сохранение
        import json
        output_file = Path('results_test') / 'sber_8cores_results.json'
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w') as f:
            json.dump(all_results, f, indent=2, default=str)

        logger.info(f"\n✅ Results saved to: {output_file}")

    # Время
    elapsed = (datetime.now() - start_time).total_seconds()
    logger.info(f"\n⏱️  Completed in: {elapsed/3600:.2f} hours")

    logger.info(f"\n{'='*80}")
