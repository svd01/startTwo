#!/usr/bin/env python3
"""
Test Run на 1 тикере - проверка перед запуском всех 96
==================================================
"""

import sys
import os
from pathlib import Path

# Change to correct directory
os.chdir('/Users/svd/startTwo')
sys.path.insert(0, '/Users/svd/startTwo')

import yaml
import pandas as pd
import logging
from datetime import datetime

# Import modules directly with full paths
sys.path.insert(0, '/Users/svd/startTwo/optimization_system')
from core.checkpoint import CheckpointManager
from core.optimizer import StrategyOptimizer

sys.path.insert(0, '/Users/svd/startTwo/optimization_system')
from results import ResultsManager
from portfolios import PortfolioCreator


def setup_logging():
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(log_dir / f"test_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
            logging.StreamHandler()
        ]
    )

    return logging.getLogger(__name__)


def main():
    logger = setup_logging()

    logger.info("="*80)
    logger.info("STARTWO TEST RUN - 1 TICKER")
    logger.info("="*80)

    # Load config
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    # Test ticker (SBER - popular, good liquidity)
    test_ticker = 'SBER'

    logger.info(f"Testing with: {test_ticker}")

    # Load data
    data_dir = Path("/Users/svd/startOne/data/historical")
    csv_file = data_dir / f"{test_ticker}.csv"

    df = pd.read_csv(csv_file)

    # Rename columns for backtesting.py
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

    df_filtered = df_filtered.set_index('date').sort_index()

    logger.info(f"Loaded {test_ticker}: {len(df_filtered)} days")

    # Optimize
    optimizer = StrategyOptimizer(config)

    start_time = datetime.now()
    results = optimizer.optimize_ticker(test_ticker, df_filtered)
    elapsed = (datetime.now() - start_time).total_seconds()

    logger.info(f"✅ Test completed in {elapsed:.1f}s: {len(results)} results")

    if results:
        # Show top 10
        sorted_results = sorted(results, key=lambda x: x['score'], reverse=True)

        logger.info("\n🏆 TOP 10 RESULTS:")
        for i, r in enumerate(sorted_results[:10], 1):
            cfg = r['config']
            strat_name = cfg['strategy']
            logger.info(
                f"{i:2d}. {strat_name:15s} "
                f"Sharpe={r['result']['sharpe']:5.2f} "
                f"Ret={r['result']['return']*100:5.1f}% "
                f"WR={r['result']['win_rate']*100:5.1f}% "
                f"Score={r['score']:.3f}"
            )

        # Save results
        results_mgr = ResultsManager(config)
        results_mgr.save_raw_results(results, f"test_{test_ticker}.json")

        df_results = results_mgr.create_multi_index_dataframe(results)
        results_mgr.save_top_tables(df_results)

        # Create portfolios (test subset)
        portfolio_creator = PortfolioCreator(config)
        portfolios = portfolio_creator.create_portfolios(df_results)

        logger.info(f"\n📊 Created {len(portfolios)} test portfolios")

        # Summary
        logger.info("\n" + "="*80)
        logger.info("TEST RUN SUMMARY")
        logger.info("="*80)
        logger.info(f"✅ Architecture: WORKING")
        logger.info(f"✅ Optimization: {len(results)} results")
        logger.info(f"✅ Time: {elapsed:.1f}s for 1 ticker")
        logger.info(f"⏱️  Estimated for 96 tickers: {elapsed * 96 / 3600:.1f} hours")
        logger.info("="*80)

        logger.info("\n🚀 READY FOR FULL RUN!")
        logger.info("To start all 96 tickers:")
        logger.info("  python3 main.py")

    else:
        logger.error("❌ No results generated!")
        logger.error("Check configuration and data")


if __name__ == "__main__":
    main()
