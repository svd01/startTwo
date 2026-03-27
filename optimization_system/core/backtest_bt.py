#!/usr/bin/env python3
"""
Backtest Engine на основе backtesting.py
=========================================
"""

# DISABLE tqdm globally BEFORE importing backtesting
import os
os.environ['TQDM_DISABLE'] = '1'

# Monkey-patch tqdm to disable progress bars
class DummyTqdm:
    def __init__(self, iterable=None, *args, **kwargs):
        self.iterable = iterable if iterable is not None else []
        self.disable = True
    def __iter__(self):
        return iter(self.iterable)
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass
    def update(self, n=1):
        pass
    def close(self):
        pass
    def set_description(self, desc):
        pass
    def refresh(self):
        pass

import tqdm as tqdm_module
tqdm_module.tqdm = DummyTqdm

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
import logging

# Import backtesting.py library
from backtesting import Backtest, Strategy
from backtesting.lib import crossover

# Import all strategies - try relative first, fall back to absolute
try:
    from .strategies_bt import STRATEGIES_BT
except ImportError:
    from core.strategies_bt import STRATEGIES_BT

logger = logging.getLogger(__name__)


class BacktestEngineBT:
    """
    Движок для бэктеста на основе backtesting.py

    Заменяет самописный BacktestEngine на проверенную библиотеку
    """

    def __init__(self, config: Dict = None):
        """
        Args:
            config: конфигурация бэктеста
        """
        self.config = config or {}

        # Параметры бэктеста
        self.commission = self.config.get('commission', 0.0005)  # 0.05%
        self.cash = self.config.get('initial_cash', 10_000)

        # Фильтры - из config
        filters_config = self.config.get('filters', {}).get('level_0', {})
        self.min_trades = filters_config.get('min_trades', 10)
        self.min_sharpe = filters_config.get('min_sharpe', 0.8)
        self.min_wr = filters_config.get('min_wr', 0.60)

        # Карта стратегий из strategies_bt.py
        self.strategies = STRATEGIES_BT

    def run(self, df: pd.DataFrame, strategy_name: str, params: Dict) -> Optional[Dict]:
        """
        Запустить бэктест с backtesting.py

        Args:
            df: данные OHLCV (must have columns: Open, High, Low, Close, Volume)
            strategy_name: название стратегии
            params: параметры стратегии

        Returns:
            результат или None (если не прошел фильтры)
        """
        if df is None or len(df) < 50:
            return None

        # Проверяем колонки
        required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
        if not all(col in df.columns for col in required_cols):
            # Try to rename
            rename_map = {
                'open': 'Open', 'high': 'High', 'low': 'Low',
                'close': 'Close', 'volume': 'Volume'
            }
            df = df.rename(columns=rename_map)

        # Get strategy class
        strategy_cls = self.strategies.get(strategy_name)
        if strategy_cls is None:
            logger.warning(f"Strategy {strategy_name} not found")
            return None

        # Create subclass with custom parameters
        class DynamicStrategy(strategy_cls):
            pass

        # Map parameter names
        param_mapping = {
            'tp': 'tp_pct',
            'ts': 'sl_pct',
            'fast': 'fast',
            'slow': 'slow',
            'sma_fast': 'sma_fast',
            'sma_slow': 'sma_slow',
            'ema_fast': 'ema_fast',
            'ema_slow': 'ema_slow',
            'rsi_period': 'rsi_period',
            'oversold': 'rsi_oversold',
            'macd_fast': 'macd_fast',
            'macd_slow': 'macd_slow',
            'macd_signal': 'macd_signal',
        }

        for key, value in params.items():
            param_name = param_mapping.get(key, key)
            setattr(DynamicStrategy, param_name, value)

        # Run backtest
        try:
            # Use correct parameter order: data first, then strategy
            bt = Backtest(
                df,
                DynamicStrategy,
                cash=self.cash,
                commission=self.commission,
                exclusive_orders=True,
                finalize_trades=True
            )

            stats = bt.run()

            # Extract metrics с валидацией
            result = {
                'sharpe': float(stats.get('Sharpe Ratio', 0)),
                'return': float(stats.get('Return [%]', 0)) / 100,  # Convert to decimal
                'win_rate': float(stats.get('Win Rate [%]', 0)) / 100 if stats.get('# Trades', 0) > 0 else 0,
                'total_trades': int(stats.get('# Trades', 0)),
                'max_drawdown': abs(float(stats.get('Max. Drawdown [%]', 0))) / 100,  # Always positive
                'avg_return': float(stats.get('Avg. Return [%]', 0)) / 100 if stats.get('# Trades', 0) > 0 else 0,
                'best_trade': float(stats.get('Best Trade [%]', 0)) / 100 if 'Best Trade [%]' in stats else 0,
                'worst_trade': float(stats.get('Worst Trade [%]', 0)) / 100 if 'Worst Trade [%]' in stats else 0,
            }

            # Calculate additional metrics
            if result['total_trades'] > 0:
                # Stability
                result['stability'] = max(0, 1 - result['max_drawdown'])
                result['avg_hold_days'] = 5
            else:
                result['stability'] = 0
                result['avg_hold_days'] = 0

            # Логирование для контроля качества
            if result['return'] > 1.0:  # > 100% return - suspicious
                logger.warning(
                    f"{strategy_name}: Unrealistic return {result['return']*100:.1f}% - "
                    f"Sharpe={result['sharpe']:.2f}, Trades={result['total_trades']}"
                )

            # Apply filters
            if result['total_trades'] < self.min_trades:
                return None
            if result['sharpe'] < self.min_sharpe:
                return None
            if result['win_rate'] < self.min_wr:
                return None

            # Additional quality filters
            if result['return'] > 0.5:  # Cap at 50% return per period
                logger.warning(f"{strategy_name}: Return capped at 50% (was {result['return']*100:.1f}%)")
                result['return'] = 0.5

            return result

        except Exception as e:
            logger.error(f"Backtest failed for {strategy_name}: {e}")
            import traceback
            traceback.print_exc()
            return None
