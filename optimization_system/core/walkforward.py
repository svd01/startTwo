#!/usr/bin/env python3
"""
Walk-Forward Validator - proper validation
==========================================
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class WalkForwardValidator:
    """Walk-Forward Validation"""

    def __init__(self, config: Dict):
        """
        Args:
            config: конфигурация WF
        """
        wf_config = config.get('wf_configs', {}).get('rolling', {})

        self.train_days = wf_config.get('train_days', 200)
        self.test_days = wf_config.get('test_days', 40)
        self.oos_days = wf_config.get('oos_days', 80)
        self.n_periods = wf_config.get('n_periods', 4)

    def run_walk_forward(
        self,
        df: pd.DataFrame,
        strategy_name: str,
        strategy_config: Dict,
        backtest_engine
    ) -> Optional[Dict]:
        """
        Запустить walk-forward validation

        Args:
            df: данные OHLCV
            strategy_name: название стратегии
            strategy_config: параметры стратегии
            backtest_engine: бэктест движок (BacktestEngineBT)

        Returns:
            aggregated results или None
        """
        if len(df) < self.train_days + self.test_days:
            return None

        results = []

        # Генерируем периоды
        periods = self._generate_periods(df)

        for i, period in enumerate(periods):
            train_df = period['train']
            test_df = period['test']

            # Run backtest on test period
            result = backtest_engine.run(test_df, strategy_name, strategy_config)

            if result is None:
                continue

            result['period'] = i
            result['train_start'] = period['train_start']
            result['train_end'] = period['train_end']
            result['test_start'] = period['test_start']
            result['test_end'] = period['test_end']

            results.append(result)

        if not results:
            return None

        # Aggregate results
        return self._aggregate_results(results, strategy_config)

    def _generate_periods(self, df: pd.DataFrame) -> List[Dict]:
        """Генерируем walk-forward периоды (ПРАВИЛЬНЫЙ ROLLING)"""
        periods = []

        total_days = len(df)
        step = self.test_days  # Сдвиг на test_days для rolling

        for i in range(self.n_periods):
            # Calculate indices для ROLLING WF
            train_start_idx = i * step
            train_end_idx = train_start_idx + self.train_days
            test_start_idx = train_end_idx
            test_end_idx = test_start_idx + self.test_days

            # Check bounds
            if test_end_idx > total_days:
                continue

            # Get data slices
            train_df = df.iloc[train_start_idx:train_end_idx]
            test_df = df.iloc[test_start_idx:test_end_idx]

            periods.append({
                'train': train_df,
                'test': test_df,
                'train_start': train_df.index.min(),
                'train_end': train_df.index.max(),
                'test_start': test_df.index.min(),
                'test_end': test_df.index.max()
            })

        return periods

    def _aggregate_results(self, results: List[Dict], config: Dict) -> Dict:
        """
        Агрегируем результаты по периодам с полным набором метрик

        IMPORTANT: Усредняем доходности (returns), НЕ суммируем!
        Это критически важно для избежания нереалистичных результатов.
        """
        results_df = pd.DataFrame(results)

        # Average metrics across periods - ВСЕ доходности усредняются
        agg = {
            'sharpe': results_df['sharpe'].mean(),
            'return': results_df['return'].mean(),  # Среднее, НЕ сумма!
            'win_rate': results_df['win_rate'].mean(),
            'total_trades': results_df['total_trades'].sum(),  # Trades суммируем
            'n_periods': len(results_df),
            'sharpe_std': results_df['sharpe'].std(),
            'return_std': results_df['return'].std(),
            'win_rate_std': results_df['win_rate'].std(),
            # Additional metrics
            'max_drawdown': results_df['max_drawdown'].max(),  # Worst drawdown
            'profit_factor': results_df.get('profit_factor', pd.Series([1.0]*len(results_df))).mean(),
            'stability': results_df.get('stability', pd.Series([0.9]*len(results_df))).mean(),
            'avg_return': results_df.get('avg_return', pd.Series([0.0]*len(results_df))).mean(),
            'best_trade': results_df.get('best_trade', pd.Series([0.0]*len(results_df))).max(),
            'worst_trade': results_df.get('worst_trade', pd.Series([0.0]*len(results_df))).min(),
            # Config
            'config': config,
            'test_date': datetime.now().isoformat()
        }

        # Логирование для контроля качества
        if agg['return'] > 0.3:  # > 30% aggregated return - suspicious
            logger.warning(
                f"High aggregated return: {agg['return']*100:.1f}% - "
                f"Sharpe={agg['sharpe']:.2f}, Periods={agg['n_periods']}"
            )

        return agg
