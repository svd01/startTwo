#!/usr/bin/env python3
"""
Results Manager - multi-index таблицы и сохранение
==================================================
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ResultsManager:
    """Менеджер результатов с multi-index"""

    def __init__(self, config: Dict):
        """
        Args:
            config: конфигурация
        """
        self.config = config
        self.results_dir = Path("results")
        self._create_dirs()

    def _create_dirs(self):
        """Создать директории для результатов"""
        dirs = [
            self.results_dir / "raw",
            self.results_dir / "processed",
            self.results_dir / "top",
            self.results_dir / "top" / "by_ticker",
            self.results_dir / "top" / "by_strategy",
            self.results_dir / "top" / "by_regime",
            self.results_dir / "summary",
            self.results_dir / "portfolios"
        ]

        for dir_path in dirs:
            dir_path.mkdir(parents=True, exist_ok=True)

        logger.info(f"Results directories created: {self.results_dir}")

    def save_raw_results(self, results: List[Dict], filename: str = "results.json"):
        """Сохранить сырые результаты"""
        file_path = self.results_dir / "raw" / filename

        try:
            with open(file_path, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            logger.info(f"✅ Raw results saved: {len(results)} results → {file_path}")
        except Exception as e:
            logger.error(f"❌ Error saving raw results: {e}")

    def load_raw_results(self, filename: str = "results.json") -> List[Dict]:
        """Загрузить сырые результаты"""
        file_path = self.results_dir / "raw" / filename

        if file_path.exists():
            try:
                with open(file_path, 'r') as f:
                    results = json.load(f)
                logger.info(f"📥 Loaded {len(results)} results from {file_path}")
                return results
            except Exception as e:
                logger.error(f"❌ Error loading results: {e}")

        return []

    def create_multi_index_dataframe(self, results: List[Dict]) -> pd.DataFrame:
        """
        Создать multi-index DataFrame

        Index levels:
        - ticker
        - strategy
        - regime
        - params_hash
        """
        if not results:
            return pd.DataFrame()

        # Flatten results
        flat_data = []
        for r in results:
            config = r['config']
            result = r['result']

            row = {
                'ticker': r['ticker'],
                'strategy': config['strategy'],
                'regime': r['regime'],
                'score': r['score'],
                # Result metrics
                'sharpe': result['sharpe'],
                'return': result['return'],
                'win_rate': result['win_rate'],
                'total_trades': result['total_trades'],
                'max_drawdown': result['max_drawdown'],
                'profit_factor': result['profit_factor'],
                'avg_trade': result['avg_trade'],
                'stability': result.get('stability', 0),
                'avg_hold_days': result.get('avg_hold_days', 0),
                # Config
                'tp': config.get('tp'),
                'ts': config.get('ts'),
            }

            # Add strategy-specific params
            if 'fast' in config:
                row['fast'] = config['fast']
            if 'slow' in config:
                row['slow'] = config['slow']
            if 'sma_fast' in config:
                row['sma_fast'] = config['sma_fast']
            if 'sma_slow' in config:
                row['sma_slow'] = config['sma_slow']
            if 'ema_fast' in config:
                row['ema_fast'] = config['ema_fast']
            if 'ema_slow' in config:
                row['ema_slow'] = config['ema_slow']
            if 'rsi_period' in config:
                row['rsi_period'] = config['rsi_period']
            if 'macd_fast' in config:
                row['macd_fast'] = config['macd_fast']
            if 'macd_slow' in config:
                row['macd_slow'] = config['macd_slow']
            if 'macd_signal' in config:
                row['macd_signal'] = config['macd_signal']

            flat_data.append(row)

        # Create DataFrame
        df = pd.DataFrame(flat_data)

        # Set multi-index
        df.set_index(['ticker', 'strategy', 'regime'], inplace=True)

        return df

    def save_top_tables(self, df: pd.DataFrame):
        """Сохранить top таблицы по категориям"""

        if df.empty:
            logger.warning("No results to save")
            return

        top_n = self.config.get('results', {}).get('top_n', 10)

        # Top overall
        top_overall = df.nlargest(top_n, 'score')
        self._save_table(top_overall, self.results_dir / "top" / "top_overall.csv")
        logger.info(f"✅ Top overall saved: {len(top_overall)} rows")

        # Top by ticker
        for ticker in df.index.get_level_values('ticker').unique():
            top_ticker = df.loc[ticker].nlargest(top_n, 'score')
            self._save_table(top_ticker, self.results_dir / "top" / "by_ticker" / f"{ticker}.csv")

        logger.info(f"✅ Top by ticker saved: {len(df.index.get_level_values('ticker').unique())} tickers")

        # Top by strategy
        for strategy in df.index.get_level_values('strategy').unique():
            top_strategy = df.loc[strategy].nlargest(top_n, 'score')
            self._save_table(top_strategy, self.results_dir / "top" / "by_strategy" / f"{strategy}.csv")

        logger.info(f"✅ Top by strategy saved: {len(df.index.get_level_values('strategy').unique())} strategies")

        # Top by regime
        for regime in df.index.get_level_values('regime').unique():
            top_regime = df.loc[regime].nlargest(top_n, 'score')
            self._save_table(top_regime, self.results_dir / "top" / "by_regime" / f"{regime}.csv")

        logger.info(f"✅ Top by regime saved: {len(df.index.get_level_values('regime').unique())} regimes")

        # Summary stats
        self._save_summary(df)

    def _save_table(self, df: pd.DataFrame, file_path: Path):
        """Сохранить таблицу в CSV"""
        df.to_csv(file_path)

    def _save_summary(self, df: pd.DataFrame):
        """Сохранить сводную статистику"""
        summary = {
            'total_results': len(df),
            'tickers': len(df.index.get_level_values('ticker').unique()),
            'strategies': len(df.index.get_level_values('strategy').unique()),
            'regimes': df.index.get_level_values('regime').unique().tolist(),
            'by_ticker': {},
            'by_strategy': {},
            'by_regime': {},
        }

        # By ticker
        for ticker in df.index.get_level_values('ticker').unique():
            ticker_df = df.loc[ticker]
            summary['by_ticker'][ticker] = {
                'count': len(ticker_df),
                'avg_sharpe': float(ticker_df['sharpe'].mean()),
                'avg_return': float(ticker_df['return'].mean()),
                'best_sharpe': float(ticker_df['sharpe'].max())
            }

        # By strategy
        for strategy in df.index.get_level_values('strategy').unique():
            strategy_df = df.loc[strategy]
            summary['by_strategy'][strategy] = {
                'count': len(strategy_df),
                'avg_sharpe': float(strategy_df['sharpe'].mean()),
                'avg_return': float(strategy_df['return'].mean())
            }

        # By regime
        for regime in df.index.get_level_values('regime').unique():
            regime_df = df.loc[regime]
            summary['by_regime'][regime] = {
                'count': len(regime_df),
                'avg_sharpe': float(regime_df['sharpe'].mean()),
                'avg_return': float(regime_df['return'].mean())
            }

        # Save
        summary_file = self.results_dir / "summary" / "summary.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)

        logger.info(f"✅ Summary saved: {summary_file}")

    def get_summary(self) -> Dict:
        """Получить сводку"""
        summary_file = self.results_dir / "summary" / "summary.json"

        if summary_file.exists():
            with open(summary_file, 'r') as f:
                return json.load(f)

        return {}
