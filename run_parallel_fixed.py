#!/usr/bin/env python3
"""
Parallel Runner - 8 cores с надежной обработкой ошибок
=======================================================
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
import traceback

# Use fork for better import handling
try:
    multiprocessing.set_start_method('fork', force=False)
except RuntimeError:
    pass

# Add to path
BASE_DIR = Path('/Users/svd/startTwo')
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / 'optimization_system'))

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


def load_ticker_data(ticker: str) -> pd.DataFrame:
    """Загрузить данные для тикера"""
    data_dir = Path("/Users/svd/startOne/data/historical")
    csv_file = data_dir / f"{ticker}.csv"

    if not csv_file.exists():
        return None

    try:
        df = pd.read_csv(csv_file)

        # Rename to Capitalized for backtesting.py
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

        if len(df_filtered) < 300:
            return None

        df_filtered = df_filtered.set_index('date').sort_index()

        # Verify required columns
        required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
        if not all(col in df_filtered.columns for col in required_cols):
            return None

        return df_filtered
    except Exception as e:
        return None


def process_single_ticker(ticker: str) -> dict:
    """
    Обработать один тикер - функция для worker process

    CRITICAL: Все импорты должны быть внутри функции!
    """
    try:
        # Import logging inside worker
        import logging
        logger = logging.getLogger(__name__)

        # Setup paths in worker
        import sys
        from pathlib import Path
        BASE_DIR = Path('/Users/svd/startTwo')
        sys.path.insert(0, str(BASE_DIR))
        sys.path.insert(0, str(BASE_DIR / 'optimization_system'))

        # Import modules inside worker
        from core.optimizer import StrategyOptimizer
        import yaml

        logger.info(f"[{ticker}] Starting...")

        # Load config
        config_file = BASE_DIR / "config.yaml"
        with open(config_file, 'r') as f:
            config = yaml.safe_load(f)

        # Load data
        df = load_ticker_data(ticker)

        if df is None:
            logger.warning(f"[{ticker}] No data available")
            return {'ticker': ticker, 'status': 'no_data', 'results': []}

        # Optimize
        optimizer = StrategyOptimizer(config)
        results = optimizer.optimize_ticker(ticker, df)

        logger.info(f"[{ticker}] ✅ Completed: {len(results)} results")

        return {
            'ticker': ticker,
            'status': 'completed',
            'results': results
        }

    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"[{ticker}] ❌ Error: {e}\n{traceback.format_exc()}")
        return {
            'ticker': ticker,
            'status': 'error',
            'error': str(e),
            'results': []
        }


def main():
    logger = setup_logging()

    logger.info("="*80)
    logger.info("STARTWO PARALLEL RUN - 8 CORES (FIXED)")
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

    try:
        with ProcessPoolExecutor(max_workers=n_workers) as executor:
            # Submit all tasks
            future_to_ticker = {
                executor.submit(process_single_ticker, ticker): ticker
                for ticker in remaining
            }

            # Process as they complete
            for future in as_completed(future_to_ticker):
                ticker = future_to_ticker[future]

                try:
                    result = future.result(timeout=7200)  # 2 hour timeout per ticker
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
                    logger.error(f"[{ticker}] Future failed: {e}", exc_info=True)
                    failed_count += 1
                    checkpoint_mgr.save_error(ticker, str(e))

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
    except Exception as e:
        logger.error(f"Executor error: {e}", exc_info=True)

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
