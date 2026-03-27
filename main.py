#!/usr/bin/env python3
"""
Main Entry Point - StartTwo Optimization
=========================================
"""

import sys
import os
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

import yaml
import pandas as pd
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any

# Import modules directly
from core.checkpoint import CheckpointManager
from core.optimizer import StrategyOptimizer

# Import results and portfolios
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
    tickers_file = config.get('tickers_file', 'tickers_2024_2025.csv')
    df = pd.read_csv(tickers_file)

    tickers = df['ticker'].tolist()

    logger.info(f"Loaded {len(tickers)} tickers from {tickers_file}")
    return tickers


def load_data(ticker: str) -> pd.DataFrame:
    """Загрузить данные для тикера"""
    from pathlib import Path

    data_dir = Path("data/historical")
    csv_file = data_dir / f"{ticker}.csv"

    if not csv_file.exists():
        logger.error(f"Data file not found: {csv_file}")
        return None

    df = pd.read_csv(csv_file)

    # Rename to Capitalized for backtesting.py
    df = df.rename(columns={
        'open': 'Open',
        'high': 'High',
        'low': 'Low',
        'close': 'Close',
        'volume': 'Volume'
    })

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


def main():
    """Main function"""
    global logger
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

    # Initialize
    optimizer = StrategyOptimizer(config)
    checkpoint_mgr = CheckpointManager()

    # Check if test run
    if len(tickers) == 96:
        logger.info("🚀 FULL RUN - 96 tickers")
    else:
        logger.info(f"🧪 TEST RUN - {len(tickers)} ticker(s)")

    # Process tickers
    start_time = datetime.now()
    all_results = []

    for ticker in tickers:
        logger.info(f"\n{'='*80}")
        logger.info(f"Processing: {ticker} ({tickers.index(ticker)+1}/{len(tickers)})")
        logger.info(f"{'='*80}")

        try:
            # Check if already completed
            existing = checkpoint_mgr.load_ticker_checkpoint(ticker)
            if existing:
                logger.info(f"✅ {ticker} already completed, loading from checkpoint")
                all_results.extend(existing)
                continue

            # Load and optimize
            data = load_data(ticker)
            if data is None:
                checkpoint_mgr.save_error(ticker, "No data available")
                continue

            results = optimizer.optimize_ticker(ticker, data)

            if results:
                logger.info(f"✅ {ticker}: {len(results)} results")
                checkpoint_mgr.save_ticker_checkpoint(ticker, results)
                all_results.extend(results)
            else:
                logger.warning(f"⚠️  {ticker}: No results passed filters")
                checkpoint_mgr.save_ticker_checkpoint(ticker, [])

        except Exception as e:
            logger.error(f"❌ {ticker}: Error - {e}", exc_info=True)
            checkpoint_mgr.save_error(ticker, str(e))

    elapsed = (datetime.now() - start_time).total_seconds()

    # Summary
    logger.info("\n" + "="*80)
    logger.info("OPTIMIZATION COMPLETED")
    logger.info("="*80)
    logger.info(f"Total time: {elapsed/3600:.1f} hours")
    logger.info(f"Total results: {len(all_results):,}")

    if not all_results:
        logger.error("❌ No results generated!")
        return

    # Process results
    logger.info("\n" + "="*80)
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
    logger.info("\n" + "="*80)
    logger.info("CREATING PORTFOLIOS")
    logger.info("="*80)

    portfolio_creator = PortfolioCreator(config)
    portfolios = portfolio_creator.create_portfolios(df)
    portfolio_creator.save_portfolios(portfolios)

    # Final summary
    summary = results_mgr.get_summary()
    logger.info("\n" + "="*80)
    logger.info("FINAL SUMMARY")
    logger.info("="*80)
    logger.info(f"Total results: {summary.get('total_results', 0):,}")
    logger.info(f"Tickers: {summary.get('tickers', 0)}")
    logger.info(f"Strategies: {summary.get('strategies', 0)}")
    logger.info(f"Regimes: {summary.get('regimes', [])}")

    # Show top 20
    if not df.empty:
        top_20 = df.nlargest(20, 'score')

        logger.info("\n🏆 TOP 20 OVERALL:")
        for i, (idx, row) in enumerate(top_20.iterrows(), 1):
            ticker, strategy, regime = idx
            logger.info(
                f"{i:2d}. {ticker:4s} {strategy:15s} {regime:7s} "
                f"Sharpe={row['sharpe']:5.2f} "
                f"Ret={row['return']*100:5.1f}% "
                f"WR={row['win_rate']*100:5.1f}%"
            )

    logger.info("\n" + "="*80)
    logger.info("✅ STARTWO OPTIMIZATION COMPLETED")
    logger.info("="*80)


if __name__ == "__main__":
    main()
