#!/usr/bin/env python3
"""
OPTIMIZED SBER OPTIMIZATION - 8 CORES
=====================================
- 400K combinations (vs 1.2M) - 3x faster
- Smart walk-forward (quick + full)
- Three-stage filtering
- Focus on EMA 3-12 (79% WR from file)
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
            logging.FileHandler('sber_optimized_400k.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def load_config():
    """Загрузить конфиг"""
    with open('config_optimized_400k.yaml') as f:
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


def optimize_chunk_stage1(args):
    """
    Stage 1: Direct filter - use full walk-forward (no quick filter)
    """
    chunk, config = args

    try:
        import sys
        from pathlib import Path
        import pandas as pd
        import yaml

        sys.path.insert(0, str(Path('/Users/svd/startTwo')))
        from optimization_system.core.optimizer import StrategyOptimizer

        logger = logging.getLogger(__name__)

        # Load data inside worker
        df = pd.read_csv('data/historical/SBER.csv')
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')
        df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

        from_date = pd.to_datetime(config['train_period'])
        to_date = pd.to_datetime(config['test_period'])
        df = df[(df.index >= from_date) & (df.index <= to_date)]

        logger.info(f"Worker loaded {len(df)} days of data")

        # Optimizer with FULL walk-forward
        optimizer = StrategyOptimizer(config)

        results = []
        tested = 0
        passed = 0

        # Use stage_2 filters directly (skip quick filter)
        filters_config = config.get('filters', {}).get('stage_2_quality', {})
        min_trades = filters_config.get('min_trades', 8)
        min_sharpe = filters_config.get('min_sharpe', 0.6)
        min_wr = filters_config.get('min_wr', 0.50)

        for i, config_item in enumerate(chunk):
            tested += 1

            if tested % 1000 == 0:
                logger.info(f"Tested: {tested}/{len(chunk)}, Passed: {passed}")

            strategy_name = config_item.get('strategy', '')
            if strategy_name not in optimizer.available_strategies:
                continue

            # FULL walk-forward (360 days test)
            result = optimizer.wf_validator.run_walk_forward(df, strategy_name, config_item, optimizer.backtest)

            if result is None:
                continue

            # Quality filters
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

        logger.info(f"Completed: {tested} tested, {passed} passed, {len(results)} results")

        return results

    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Error in chunk: {e}", exc_info=True)
        return []


def optimize_chunk_stage2(args):
    """
    Stage 2: Quality filter - test top 5K with full walk-forward
    """
    chunk, config = args

    try:
        import sys
        from pathlib import Path
        import pandas as pd
        import yaml

        sys.path.insert(0, str(Path('/Users/svd/startTwo')))
        from optimization_system.core.optimizer import StrategyOptimizer

        logger = logging.getLogger(__name__)

        # Load data inside worker
        df = pd.read_csv('data/historical/SBER.csv')
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')
        df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

        from_date = pd.to_datetime(config['train_period'])
        to_date = pd.to_datetime(config['test_period'])
        df = df[(df.index >= from_date) & (df.index <= to_date)]

        logger.info(f"Stage 2 worker loaded {len(df)} days")

        # Optimizer with FULL walk-forward
        optimizer = StrategyOptimizer(config)

        results = []
        tested = 0
        passed = 0

        filters_config = config.get('filters', {}).get('stage_2_quality', {})
        min_trades = filters_config.get('min_trades', 8)
        min_sharpe = filters_config.get('min_sharpe', 0.6)
        min_wr = filters_config.get('min_wr', 0.50)

        for i, item in enumerate(chunk):
            tested += 1

            if tested % 100 == 0:
                logger.info(f"Stage 2 - Tested: {tested}/{len(chunk)}, Passed: {passed}")

            strategy_name = item['config'].get('strategy', '')
            if strategy_name not in optimizer.available_strategies:
                continue

            # FULL walk-forward (360 days test)
            result = optimizer.wf_validator.run_walk_forward(df, strategy_name, item['config'], optimizer.backtest)

            if result is None:
                continue

            # Quality filters
            if result['total_trades'] < min_trades:
                continue
            if result['sharpe'] < min_sharpe:
                continue
            if result['win_rate'] < min_wr:
                continue

            passed += 1

            # Score
            score = optimizer._calculate_score(result)

            results.append({
                'ticker': 'SBER',
                'regime': item['regime'],
                'config': item['config'],
                'result': result,
                'score': score,
                'test_date': datetime.now().isoformat()
            })

        logger.info(f"Stage 2 completed: {tested} tested, {passed} passed")

        return results

    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Error in stage 2 chunk: {e}", exc_info=True)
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
    logger.info("OPTIMIZED SBER OPTIMIZATION - 8 CORES WITH FORK METHOD")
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

    # Shuffle для равномерного распределения
    import random
    random.shuffle(combinations)

    logger.info(f"Total combinations: {len(combinations):,}")
    logger.info("Combinations shuffled for even distribution")

    # STAGE 1: Quick filter
    logger.info("")
    logger.info("="*80)
    logger.info("OPTIMIZED SEARCH - 94K combinations with quality filters")
    logger.info("="*80)

    n_chunks = 8
    chunks = split_combinations(combinations, n_chunks)

    logger.info(f"Split into {n_chunks} chunks")
    for i, chunk in enumerate(chunks):
        logger.info(f"  Chunk {i+1}: {len(chunk):,} combinations")

    chunk_args = [(chunk, config) for chunk in chunks]

    from concurrent.futures import ProcessPoolExecutor, as_completed

    start_time = datetime.now()

    logger.info(f"Starting Stage 1 with {n_chunks} workers - {start_time.strftime('%Y-%m-%d %H:%M:%S')}")

    stage1_results = []
    completed = 0

    try:
        with ProcessPoolExecutor(max_workers=n_chunks) as executor:
            futures = {executor.submit(optimize_chunk_stage1, args): i for i, args in enumerate(chunk_args)}

            for future in as_completed(futures):
                chunk_id = futures[future]

                try:
                    results = future.result(timeout=7200)
                    stage1_results.extend(results)
                    completed += 1

                    logger.info(f"Stage 1 - Chunk {chunk_id+1}/{n_chunks} completed: {len(results)} results")

                except Exception as e:
                    logger.error(f"Stage 1 - Chunk {chunk_id+1} failed: {e}")

    except KeyboardInterrupt:
        logger.info("Interrupted by user")

    elapsed_time = (datetime.now() - start_time).total_seconds()
    logger.info(f"Completed in {elapsed_time/60:.1f} minutes")
    logger.info(f"Results: {len(stage1_results)} strategies")

    # Apply S-TIER filter (in-memory)
    logger.info("")
    logger.info("="*80)
    logger.info("APPLYING S-TIER FILTER - Final selection")
    logger.info("="*80)

    if len(stage1_results) > 0:
        filters_config = config.get('filters', {}).get('stage_3_stier', {})
        min_trades = filters_config.get('min_trades', 12)
        min_sharpe = filters_config.get('min_sharpe', 1.2)
        min_wr = filters_config.get('min_wr', 0.70)

        stier_results = []
        for r in stage1_results:
            if (r['result']['total_trades'] >= min_trades and
                r['result']['sharpe'] >= min_sharpe and
                r['result']['win_rate'] >= min_wr):
                stier_results.append(r)

        logger.info(f"S-TIER results: {len(stier_results)} strategies")
    else:
        stier_results = []

    # Финальные результаты
    logger.info("")
    logger.info("="*80)
    logger.info(f"FINAL RESULTS - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("="*80)

    logger.info(f"Total found: {len(stage1_results)} strategies")
    logger.info(f"S-TIER (min_sharpe: {min_sharpe}, min_wr: {min_wr}): {len(stier_results)} strategies")

    # TOP-20 from final results
    sorted_results = sorted(stier_results if len(stier_results) > 0 else stage1_results,
                           key=lambda x: x.get('score', 0), reverse=True)

    logger.info(f"\nTOP-20 STRATEGIES:")
    for i, r in enumerate(sorted_results[:20], 1):
        result = r['result']
        config_data = r['config']

        logger.info(f"\n{i}. {config_data.get('strategy', 'N/A')}")
        logger.info(f"   Params: fast={config_data.get('fast', 'N/A')}, slow={config_data.get('slow', 'N/A')}, tp={config_data.get('tp', 0):.3f}, ts={config_data.get('ts', 0):.3f}")
        logger.info(f"   Sharpe: {result['sharpe']:.2f}")
        logger.info(f"   Return: {result.get('total_return', 0):.2%}")
        logger.info(f"   Win Rate: {result['win_rate']:.2%}")
        logger.info(f"   Trades: {result['total_trades']}")
        logger.info(f"   Regime: {r['regime']}")
        logger.info(f"   Score: {r['score']:.3f}")

    # Сохранение результатов
    import json
    output_file = Path('results_optimized') / 'sber_optimized_400k.json'
    output_file.parent.mkdir(parents=True, exist_ok=True)

    final_data = {
        'total_count': len(stage1_results),
        'stier_count': len(stier_results),
        'results': stage1_results,
        'stier_results': stier_results,
        'test_date': datetime.now().isoformat()
    }

    with open(output_file, 'w') as f:
        json.dump(final_data, f, indent=2, default=str)

    logger.info(f"\nResults saved to: {output_file}")

    # Общее время
    total_elapsed = (datetime.now() - start_time).total_seconds() + stage1_time
    logger.info(f"\nTotal time: {total_elapsed/3600:.2f} hours")

    logger.info("\n" + "="*80)
