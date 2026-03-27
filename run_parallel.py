#!/usr/bin/env python3
"""
Parallel Runner - 4 cores для максимальной скорости
==================================================
"""

import sys
import os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import logging
from datetime import datetime
import yaml
import pandas as pd
import multiprocessing

# Use fork instead of spawn for better import handling on macOS
try:
    multiprocessing.set_start_method('fork')
except RuntimeError:
    pass  # Already set

# Add to path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / 'optimization_system'))

from core.optimizer import StrategyOptimizer
from core.checkpoint import CheckpointManager


def setup_logging():
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = log_dir / f"parallel_run_{timestamp}.log"

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] [%(process)d] %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )

    return logging.getLogger(__name__)


def load_config(config_file: str = "config.yaml") -> dict:
    with open(config_file, 'r') as f:
        return yaml.safe_load(f)


def load_ticker_data(ticker: str, data_dir: Path, logger=None) -> pd.DataFrame:
    """Загрузить данные для тикера с правильными колонками для backtesting.py"""
    if logger is None:
        import logging
        logger = logging.getLogger(__name__)

    csv_file = data_dir / f"{ticker}.csv"

    if not csv_file.exists():
        return None

    # Load with lowercase column names
    df = pd.read_csv(csv_file)

    # Rename to uppercase for backtesting.py
    df = df.rename(columns={
        'date': 'date',
        'open': 'Open',
        'high': 'High',
        'low': 'Low',
        'close': 'Close',
        'volume': 'Volume'
    })

    df['date'] = pd.to_datetime(df['date'])

    # Filter 2024-2025
    df_filtered = df[
        (df['date'] >= '2024-01-01') &
        (df['date'] <= '2025-12-31')
    ]

    if len(df_filtered) < 300:  # Нужно больше для WF
        return None

    # Set date as index
    df_filtered = df_filtered.set_index('date').sort_index()

    # Verify required columns
    required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    if not all(col in df_filtered.columns for col in required_cols):
        logger.error(f"[{ticker}] Missing required columns: {df_filtered.columns.tolist()}")
        return None

    return df_filtered


def process_single_ticker(ticker: str, config: dict) -> dict:
    """
    Обработать один тикер

    Returns:
        dict с результатами
    """
    import logging
    import sys
    from pathlib import Path

    # Setup paths in worker process
    sys.path.insert(0, str(Path('/Users/svd/startTwo')))
    sys.path.insert(0, str(Path('/Users/svd/startTwo/optimization_system')))

    # Import modules in worker process
    from core.optimizer import StrategyOptimizer

    logger = logging.getLogger(__name__)

    logger.info(f"[{ticker}] Starting...")

    # Load data
    data_dir = Path("/Users/svd/startOne/data/historical")
    df = load_ticker_data(ticker, data_dir, logger)

    if df is None:
        logger.warning(f"[{ticker}] No data available")
        return {'ticker': ticker, 'status': 'no_data', 'results': []}

    # Optimize
    optimizer = StrategyOptimizer(config)
    results = optimizer.optimize_ticker(ticker, df)

    logger.info(f"[{ticker}] Completed: {len(results)} results")

    return {
        'ticker': ticker,
        'status': 'completed',
        'results': results
    }


def main():
    logger = setup_logging()

    logger.info("="*80)
    logger.info("STARTWO PARALLEL RUN - 8 CORES")
    logger.info("="*80)

    # Load config
    config = load_config()
    logger.info(f"Config loaded")

    # Load tickers
    tickers_file = config.get('tickers_file', 'tickers_2024_2025.csv')
    df_tickers = pd.read_csv(tickers_file)
    tickers = df_tickers['ticker'].tolist()

    logger.info(f"Tickers to process: {len(tickers)}")

    # Check for completed tickers
    checkpoint_mgr = CheckpointManager()
    completed = checkpoint_mgr.get_completed_tickers()

    remaining = [t for t in tickers if t not in completed]
    logger.info(f"Already completed: {len(completed)}")
    logger.info(f"Remaining to process: {len(remaining)}")

    if not remaining:
        logger.info("✅ All tickers already completed!")
        return

    # Process with 8 workers
    n_workers = 8
    logger.info(f"Starting parallel processing with {n_workers} workers...")

    start_time = datetime.now()
    all_results = []
    completed_count = 0
    failed_count = 0

    with ProcessPoolExecutor(max_workers=n_workers) as executor:
        # Submit all tasks
        future_to_ticker = {
            executor.submit(process_single_ticker, ticker, config): ticker
            for ticker in remaining
        }

        # Process as they complete
        for future in as_completed(future_to_ticker):
            ticker = future_to_ticker[future]

            try:
                result = future.result()
                all_results.extend(result.get('results', []))

                if result['status'] == 'completed':
                    completed_count += 1
                    # Save checkpoint
                    checkpoint_mgr.save_ticker_checkpoint(
                        ticker,
                        result['results']
                    )
                else:
                    failed_count += 1

                # Progress
                total_processed = completed_count + failed_count
                elapsed = (datetime.now() - start_time).total_seconds()
                avg_time = elapsed / total_processed if total_processed > 0 else 0
                remaining_count = len(remaining) - total_processed
                eta_seconds = avg_time * remaining_count

                logger.info(
                    f"Progress: {total_processed}/{len(remaining)} "
                    f"({completed_count} ok, {failed_count} failed) | "
                    f"ETA: {eta_seconds/3600:.1f}h"
                )

            except Exception as e:
                logger.error(f"[{ticker}] Error: {e}", exc_info=True)
                failed_count += 1
                checkpoint_mgr.save_error(ticker, str(e))

    elapsed_total = (datetime.now() - start_time).total_seconds()

    # Summary
    logger.info("\n" + "="*80)
    logger.info("PARALLEL RUN COMPLETED")
    logger.info("="*80)
    logger.info(f"Total time: {elapsed_total/3600:.1f} hours")
    logger.info(f"Completed: {completed_count}")
    logger.info(f"Failed: {failed_count}")
    logger.info(f"Total results: {len(all_results):,}")

    # Save combined results
    if all_results:
        from results import ResultsManager
        results_mgr = ResultsManager(config)
        results_mgr.save_raw_results(all_results)

        df_results = results_mgr.create_multi_index_dataframe(all_results)
        results_mgr.save_top_tables(df_results)

        # Create portfolios
        from portfolios import PortfolioCreator
        portfolio_creator = PortfolioCreator(config)
        portfolios = portfolio_creator.create_portfolios(df_results)
        portfolio_creator.save_portfolios(portfolios)

        logger.info(f"\n✅ Results saved, portfolios created: {len(portfolios)}")

    logger.info("\n" + "="*80)
    logger.info("✅ STARTWO PARALLEL RUN COMPLETED")
    logger.info("="*80)


if __name__ == "__main__":
    main()
