#!/usr/bin/env python3
"""
Main Entry Point - StartTwo Optimization
=========================================
"""

import sys
import yaml
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

from core.checkpoint import CheckpointManager
from core.optimizer import StrategyOptimizer
from results import ResultsManager
from portfolios import PortfolioCreator


def setup_logging():
    """Настроить логирование"""
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] [%(name)s] %(message)s',
        handlers=[
            logging.FileHandler(log_dir / f"optimization_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
            logging.StreamHandler()
        ]
    )

    return logging.getLogger(__name__)


def load_config(config_file: str = "config.yaml") -> Dict:
    """Загрузить конфигурацию"""
    with open(config_file, 'r') as f:
        return yaml.safe_load(f)


def load_tickers(config: Dict) -> List[str]:
    """Загрузить список тикеров"""
    import pandas as pd

    tickers_file = config.get('tickers_file', 'tickers_2024_2025.csv')
    df = pd.read_csv(tickers_file)

    tickers = df['ticker'].tolist()

    logger.info(f"Loaded {len(tickers)} tickers from {tickers_file}")
    return tickers


def load_data(ticker: str) -> Dict:
    """Загрузить данные для тикера"""
    import pandas as pd
    from pathlib import Path

    data_dir = Path("data/historical")
    csv_file = data_dir / f"{ticker}.csv"

    if not csv_file.exists():
        logger.error(f"Data file not found: {csv_file}")
        return None

    df = pd.read_csv(csv_file)
    df['date'] = pd.to_datetime(df['date'])

    # Filter by period
    train_start = pd.to_datetime('2024-01-01')
    test_end = pd.to_datetime('2025-12-31')

    df_filtered = df[
        (df['date'] >= train_start) &
        (df['date'] <= test_end)
    ]

    if len(df_filtered) < 200:
        logger.error(f"Not enough data for {ticker}: {len(df_filtered)} days")
        return None

    df_filtered = df_filtered.set_index('date').sort_index()

    logger.info(f"Loaded {ticker}: {len(df_filtered)} days ({df_filtered.index.min()} → {df_filtered.index.max()})")

    return df_filtered


def run_single_ticker(ticker: str, config: Dict, optimizer: StrategyOptimizer) -> List[Dict]:
    """Запустить оптимизацию для одного тикера"""
    logger.info(f"="*80)
    logger.info(f"Processing ticker: {ticker}")
    logger.info(f"="*80)

    # Load data
    data = load_data(ticker)
    if data is None:
        return []

    # Optimize
    results = optimizer.optimize_ticker(ticker, data)

    return results


def run_parallel_optimization(config: Dict, tickers: List[str]):
    """Запустить параллельную оптимизацию на 4 ядрах"""
    from multiprocessing import Pool, cpu_count
    import signal
    import time

    n_workers = min(4, cpu_count())
    logger.info(f"Starting parallel optimization with {n_workers} workers")
    logger.info(f"Total tickers: {len(tickers)}")

    # Optimizer and checkpoint manager
    optimizer = StrategyOptimizer(config)
    checkpoint_mgr = CheckpointManager()

    # Check for resume
    remaining_tickers = checkpoint_mgr.get_remaining_tickers(tickers)
    completed = checkpoint_mgr.get_completed_tickers()

    if completed:
        logger.info(f"Resuming: {len(completed)} already completed, {len(remaining_tickers)} remaining")

    tickers_to_process = remaining_tickers if remaining_tickers else tickers

    # Process function
    def process_ticker(ticker):
        try:
            logger.info(f"[{ticker}] Starting...")
            start_time = time.time()

            results = run_single_ticker(ticker, config, optimizer)

            elapsed = time.time() - start_time
            logger.info(f"[{ticker}] Completed in {elapsed:.1f}s: {len(results)} results")

            # Save checkpoint
            checkpoint_mgr.save_ticker_checkpoint(ticker, results)

            return ticker, len(results), None

        except Exception as e:
            logger.error(f"[{ticker}] Failed: {e}", exc_info=True)
            checkpoint_mgr.save_error(ticker, str(e))
            return ticker, 0, str(e)

    # Run in parallel
    start_time = time.time()

    with Pool(processes=n_workers) as pool:
        results = pool.map(process_ticker, tickers_to_process)

    elapsed = time.time() - start_time

    # Summary
    completed_count = sum(1 for t in results if t[2] is None)
    failed_count = sum(1 for t in results if t[2] is not None)
    total_results = sum(t[1] for t in results)

    logger.info("="*80)
    logger.info("OPTIMIZATION COMPLETED")
    logger.info("="*80)
    logger.info(f"Total time: {elapsed/3600:.1f} hours")
    logger.info(f"Completed: {completed_count}/{len(tickers_to_process)}")
    logger.info(f"Failed: {failed_count}/{len(tickers_to_process)}")
    logger.info(f"Total results: {total_results:,}")

    # Load all results
    all_results = []
    for ticker in tickers:
        checkpoint_results = checkpoint_mgr.load_ticker_checkpoint(ticker)
        if checkpoint_results:
            all_results.extend(checkpoint_results)

    logger.info(f"Loaded {len(all_results)} results from checkpoints")

    return all_results


def main():
    """Main function"""
    logger = setup_logging()

    logger.info("="*80)
    logger.info("STARTWO OPTIMIZATION")
    logger.info("="*80)
    logger.info(f"Started at: {datetime.now()}")

    # Load config
    config = load_config()
    logger.info(f"Config loaded: {config.get('tickers_file')}")

    # Load tickers
    tickers = load_tickers(config)
    logger.info(f"Tickers to process: {len(tickers)}")

    # Run optimization
    all_results = run_parallel_optimization(config, tickers)

    if not all_results:
        logger.error("No results generated!")
        return

    # Process results
    logger.info("="*80)
    logger.info("PROCESSING RESULTS")
    logger.info("="*80)

    results_mgr = ResultsManager(config)
    results_mgr.save_raw_results(all_results)

    # Create multi-index DataFrame
    df = results_mgr.create_multi_index_dataframe(all_results)
    logger.info(f"Created multi-index DataFrame: {len(df)} rows")

    # Save top tables
    results_mgr.save_top_tables(df)

    # Create portfolios
    logger.info("="*80)
    logger.info("CREATING PORTFOLIOS")
    logger.info("="*80)

    portfolio_creator = PortfolioCreator(config)
    portfolios = portfolio_creator.create_portfolios(df)
    portfolio_creator.save_portfolios(portfolios)

    # Final summary
    summary = results_mgr.get_summary()
    logger.info("="*80)
    logger.info("FINAL SUMMARY")
    logger.info("="*80)
    logger.info(f"Total results: {summary.get('total_results', 0):,}")
    logger.info(f"Tickers: {summary.get('tickers', 0)}")
    logger.info(f"Strategies: {summary.get('strategies', 0)}")
    logger.info(f"Regimes: {summary.get('regimes', [])}")

    logger.info("="*80)
    logger.info("✅ STARTWO OPTIMIZATION COMPLETED")
    logger.info("="*80)


if __name__ == "__main__":
    main()
