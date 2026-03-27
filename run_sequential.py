#!/usr/bin/env python3
"""
Sequential Runner - обрабатывает тикеры один за другим
=======================================================
Работает надежнее multiprocessing на macOS
"""

import sys
import os
from pathlib import Path
import logging
from datetime import datetime
import yaml
import pandas as pd

# Add to path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / 'optimization_system'))

from core.optimizer import StrategyOptimizer
from core.checkpoint import CheckpointManager


def setup_logging():
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = log_dir / f"sequential_run_{timestamp}.log"

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )

    return logging.getLogger(__name__)


def load_config(config_file: str = "config.yaml") -> dict:
    with open(config_file, 'r') as f:
        return yaml.safe_load(f)


def load_ticker_data(ticker: str, data_dir: Path) -> pd.DataFrame:
    """Загрузить данные для тикера"""
    csv_file = data_dir / f"{ticker}.csv"

    if not csv_file.exists():
        return None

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

    # Set date as index
    df_filtered = df_filtered.set_index('date').sort_index()

    # Verify required columns
    required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    if not all(col in df_filtered.columns for col in required_cols):
        return None

    return df_filtered


def main():
    logger = setup_logging()

    logger.info("="*80)
    logger.info("STARTWO SEQUENTIAL RUN")
    logger.info("="*80)

    # Load config
    config = load_config()
    logger.info(f"Config loaded")

    # Load tickers
    tickers_file = config.get('tickers_file', 'tickers_2024_2025.csv')
    df_tickers = pd.read_csv(tickers_file)
    tickers = df_tickers['ticker'].tolist()

    logger.info(f"Tickers to process: {len(tickers)}")

    # Initialize
    optimizer = StrategyOptimizer(config)
    checkpoint_mgr = CheckpointManager()

    # Check for completed tickers
    completed = checkpoint_mgr.get_completed_tickers()
    remaining = [t for t in tickers if t not in completed]

    logger.info(f"Already completed: {len(completed)}")
    logger.info(f"Remaining to process: {len(remaining)}")

    if not remaining:
        logger.info("✅ All tickers already completed!")
        return

    # Process tickers sequentially
    start_time = datetime.now()
    all_results = []
    completed_count = 0
    failed_count = 0

    for i, ticker in enumerate(remaining, 1):
        logger.info("")
        logger.info("="*80)
        logger.info(f"Processing: {ticker} ({i}/{len(remaining)})")
        logger.info("="*80)

        try:
            # Load data
            data_dir = Path("/Users/svd/startOne/data/historical")
            df = load_ticker_data(ticker, data_dir)

            if df is None:
                logger.warning(f"[{ticker}] No data available")
                failed_count += 1
                checkpoint_mgr.save_error(ticker, "No data available")
                continue

            # Optimize
            logger.info(f"[{ticker}] Starting optimization...")
            results = optimizer.optimize_ticker(ticker, df)

            if results:
                logger.info(f"[{ticker}] ✅ Completed: {len(results)} results")
                checkpoint_mgr.save_ticker_checkpoint(ticker, results)
                all_results.extend(results)
                completed_count += 1
            else:
                logger.warning(f"[{ticker}] ⚠️  No results passed filters")
                checkpoint_mgr.save_ticker_checkpoint(ticker, [])
                completed_count += 1  # Still counts as completed

            # Progress
            elapsed = (datetime.now() - start_time).total_seconds()
            avg_time = elapsed / i
            remaining_count = len(remaining) - i
            eta_seconds = avg_time * remaining_count

            logger.info(
                f"Progress: {i}/{len(remaining)} | "
                f"Time: {avg_time/60:.1f} min/ticker | "
                f"ETA: {eta_seconds/3600:.1f} hours"
            )

        except Exception as e:
            logger.error(f"[{ticker}] ❌ Error: {e}", exc_info=True)
            failed_count += 1
            checkpoint_mgr.save_error(ticker, str(e))

    elapsed_total = (datetime.now() - start_time).total_seconds()

    # Summary
    logger.info("")
    logger.info("="*80)
    logger.info("SEQUENTIAL RUN COMPLETED")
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

    logger.info("")
    logger.info("="*80)
    logger.info("✅ STARTWO SEQUENTIAL RUN COMPLETED")
    logger.info("="*80)


if __name__ == "__main__":
    main()
