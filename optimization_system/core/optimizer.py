#!/usr/bin/env python3
"""
Strategy Optimizer - максимальный перебор с regime detection
===========================================================
"""

import pandas as pd
import numpy as np
import itertools
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

from .backtest_bt import BacktestEngineBT
from .walkforward import WalkForwardValidator

# Try relative import first, fall back to absolute
try:
    from ..indicators.base import detect_regime
except ImportError:
    from indicators.base import detect_regime

logger = logging.getLogger(__name__)


class StrategyOptimizer:
    """Оптимизатор с максимальным перебором"""

    def __init__(self, config: Dict):
        """
        Args:
            config: конфигурация из config.yaml
        """
        self.config = config
        self.backtest = BacktestEngineBT(config.get('filters', {}))  # ИСПОЛЬЗУЕМ БИБЛИОТЕКУ
        self.wf_validator = WalkForwardValidator(config)

        # Стратегии теперь в backtest_bt.py
        # 5 лонг + 6 шорт = 11 стратегий
        self.available_strategies = [
            'ema_long', 'sma_long', 'sma_ema_long', 'rsi_long', 'macd_long',
            'ema_short', 'sma_short', 'sma_ema_short', 'rsi_short', 'macd_short', 'bbands_short'
        ]

        logger.info(f"Optimizer initialized with {len(self.available_strategies)} strategies (5 long + 6 short) + Walk-Forward + backtesting.py library")

    def generate_parameter_combinations(self, ticker: str) -> List[Dict]:
        """
        Сгенерировать ВСЕ комбинации параметров

        Returns:
            список конфигураций для тестирования (5 long + 6 short стратегий)
        """
        params = self.config.get('parameters', {})
        combinations = []

        # TP и SL общие для всех
        tp_values = params.get('tp', [])
        ts_values = params.get('ts', [])

        # ==================== EMA STRATEGIES ====================
        ema_fast = params.get('ema', {}).get('fast', [])
        ema_slow = params.get('ema', {}).get('slow', [])

        for fast, slow in itertools.product(ema_fast, ema_slow):
            if fast < slow:
                for tp, ts in itertools.product(tp_values, ts_values):
                    if tp / ts >= 1.3:
                        # EMA Long
                        combinations.append({
                            'strategy': 'ema_long',
                            'fast': fast,
                            'slow': slow,
                            'tp': tp,
                            'ts': ts
                        })
                        # EMA Short (те же параметры)
                        combinations.append({
                            'strategy': 'ema_short',
                            'fast': fast,
                            'slow': slow,
                            'tp': tp,
                            'ts': ts
                        })

        # ==================== SMA STRATEGIES ====================
        sma_fast = params.get('sma', {}).get('fast', [])
        sma_slow = params.get('sma', {}).get('slow', [])

        for fast, slow in itertools.product(sma_fast, sma_slow):
            if fast < slow:
                for tp, ts in itertools.product(tp_values, ts_values):
                    if tp / ts >= 1.3:
                        # SMA Long
                        combinations.append({
                            'strategy': 'sma_long',
                            'fast': fast,
                            'slow': slow,
                            'tp': tp,
                            'ts': ts
                        })
                        # SMA Short
                        combinations.append({
                            'strategy': 'sma_short',
                            'fast': fast,
                            'slow': slow,
                            'tp': tp,
                            'ts': ts
                        })

        # ==================== SMA + EMA BOTH ====================
        # Ограничиваем для скорости (берем первые 10 значений)
        for sma_f, sma_s in itertools.product(sma_fast[:10], sma_slow[:10]):
            if sma_f < sma_s:
                for ema_f, ema_s in itertools.product(ema_fast[:10], ema_slow[:10]):
                    if ema_f < ema_s:
                        for tp, ts in itertools.product(tp_values, ts_values):
                            if tp / ts >= 1.3:
                                # SMA+EMA Long
                                combinations.append({
                                    'strategy': 'sma_ema_long',
                                    'sma_fast': sma_f,
                                    'sma_slow': sma_s,
                                    'ema_fast': ema_f,
                                    'ema_slow': ema_s,
                                    'tp': tp,
                                    'ts': ts
                                })
                                # SMA+EMA Short
                                combinations.append({
                                    'strategy': 'sma_ema_short',
                                    'sma_fast': sma_f,
                                    'sma_slow': sma_s,
                                    'ema_fast': ema_f,
                                    'ema_slow': ema_s,
                                    'tp': tp,
                                    'ts': ts
                                })

        # ==================== RSI STRATEGIES ====================
        rsi_periods = params.get('rsi', {}).get('period', [])
        rsi_oversold = params.get('rsi', {}).get('oversold', [])

        for period in rsi_periods:
            for oversold in rsi_oversold:
                for tp, ts in itertools.product(tp_values, ts_values):
                    if tp / ts >= 1.3:
                        # RSI Long (oversold)
                        combinations.append({
                            'strategy': 'rsi_long',
                            'rsi_period': period,
                            'oversold': oversold,
                            'overbought': 100 - oversold,
                            'tp': tp,
                            'ts': ts
                        })
                        # RSI Short (overbought)
                        combinations.append({
                            'strategy': 'rsi_short',
                            'rsi_period': period,
                            'oversold': 100 - oversold,  # reverse
                            'overbought': oversold,
                            'tp': tp,
                            'ts': ts
                        })

        # ==================== MACD STRATEGIES ====================
        macd_fast = params.get('macd', {}).get('fast', [])
        macd_slow = params.get('macd', {}).get('slow', [])
        macd_signal = params.get('macd', {}).get('signal', [])

        for fast, slow, sig in itertools.product(macd_fast, macd_slow, macd_signal):
            if fast < slow:
                for tp, ts in itertools.product(tp_values, ts_values):
                    if tp / ts >= 1.3:
                        # MACD Long
                        combinations.append({
                            'strategy': 'macd_long',
                            'macd_fast': fast,
                            'macd_slow': slow,
                            'macd_signal': sig,
                            'tp': tp,
                            'ts': ts
                        })
                        # MACD Short
                        combinations.append({
                            'strategy': 'macd_short',
                            'macd_fast': fast,
                            'macd_slow': slow,
                            'macd_signal': sig,
                            'tp': tp,
                            'ts': ts
                        })

        # ==================== BOLLINGER BANDS SHORT ====================
        bb_period = params.get('bollinger', {}).get('period', [15, 20, 25])
        bb_std = params.get('bollinger', {}).get('std', [1.5, 2.0, 2.5])

        for period, std in itertools.product(bb_period, bb_std):
            for tp, ts in itertools.product(tp_values, ts_values):
                if tp / ts >= 1.3:
                    combinations.append({
                        'strategy': 'bbands_short',
                        'period': period,
                        'std_dev': std,
                        'tp': tp,
                        'ts': ts
                    })

        logger.info(f"Generated {len(combinations)} parameter combinations for {ticker}")
        return combinations

    def optimize_ticker(self, ticker: str, df: pd.DataFrame) -> List[Dict]:
        """
        Оптимизировать один тикер с regime detection

        Args:
            ticker: тикер
            df: данные OHLCV

        Returns:
            список результатов с regime labels
        """
        logger.info(f"[{ticker}] Starting optimization...")

        # Detect regime
        regime = detect_regime(df)
        logger.info(f"[{ticker}] Regime: {regime}")

        # Generate combinations
        combinations = self.generate_parameter_combinations(ticker)

        # Get filters config
        filters_config = self.config.get('filters', {}).get('level_0', {})

        logger.info(f"[{ticker}] Testing {len(combinations)} combinations...")

        # Test each combination
        results = []
        tested = 0
        passed = 0

        for i, config in enumerate(combinations):
            tested += 1

            # Прогресс каждые 100
            if tested % 100 == 0:
                logger.info(f"[{ticker}] Tested: {tested}/{len(combinations)}, Passed: {passed}")

            # Get strategy name
            strategy_name = config['strategy']

            if strategy_name not in self.available_strategies:
                continue

            # Run walk-forward validation
            result = self.wf_validator.run_walk_forward(df, strategy_name, config, self.backtest)

            if result is None:
                continue

            # Level 0 filter
            min_trades = filters_config.get('min_trades', 10)
            min_sharpe = filters_config.get('min_sharpe', 0.2)
            min_wr = filters_config.get('min_wr', 0.35)

            if result['total_trades'] < min_trades:
                continue
            if result['sharpe'] < min_sharpe:
                continue
            if result['win_rate'] < min_wr:
                continue

            passed += 1

            # Calculate score
            score = self._calculate_score(result)

            results.append({
                'ticker': ticker,
                'regime': regime,
                'config': config,
                'result': result,
                'score': score,
                'test_date': datetime.now().isoformat()
            })

        logger.info(f"[{ticker}] Completed: {tested} tested, {passed} passed, {len(results)} final")

        return results

    def _calculate_score(self, result: Dict) -> float:
        """Рассчитать multi-objective score"""
        weights = self.config.get('scoring', {}).get('weights', {
            'sharpe': 0.40,
            'return': 0.30,
            'win_rate': 0.20,
            'stability': 0.10
        })

        # Normalize
        sharpe_norm = min(result['sharpe'] / 5.0, 1.0)
        return_norm = min(result['return'] / 1.0, 1.0)
        wr_norm = result['win_rate']
        stability_norm = result.get('stability', 0.9)

        score = (
            sharpe_norm * weights['sharpe'] +
            return_norm * weights['return'] +
            wr_norm * weights['win_rate'] +
            stability_norm * weights['stability']
        )

        return score
