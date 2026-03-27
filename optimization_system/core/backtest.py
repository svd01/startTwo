#!/usr/bin/env python3
"""
Backtest Engine - исполнение стратегий
======================================
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class BacktestEngine:
    """Движок для бэктеста с early stopping"""

    def __init__(self, config: Dict = None):
        """
        Args:
            config: конфигурация бэктеста
        """
        self.config = config or {}
        # Float → int для скорости
        self.commission = int(self.config.get('commission', 0.0005) * 10000)  # basis points
        self.tax_rate = int(self.config.get('tax_rate', 0.13) * 100)  # percent

        # Early stopping thresholds - int
        self.early_stop_wr = int(self.config.get('early_stop_wr', 0.50) * 100)  # percent
        self.early_stop_sharpe = int(self.config.get('early_stop_sharpe', 0.9) * 100)  # int
        self.early_stop_trades = self.config.get('early_stop_trades', 10)  # already int

    def run(self, df: pd.DataFrame, strategy: Callable, strategy_config: Dict) -> Optional[Dict]:
        """
        Запустить бэктест с early stopping

        Args:
            df: данные OHLCV
            strategy: функция стратегии
            strategy_config: параметры стратегии

        Returns:
            результат или None (если отсеялся early stopping)
        """
        if df is None or len(df) < 50:
            return None

        df = df.copy()

        # Рассчитать индикаторы и сигналы
        signals = strategy(df, strategy_config)

        if signals is None or len(signals) == 0:
            return None

        # Исполнить сделки с early stopping
        result = self._execute_trades(df, signals, strategy_config)

        if result is None:
            return None

        # Применить комиссию и налог
        result = self._apply_costs(result)

        return result

    def _execute_trades(self, df: pd.DataFrame, signals: pd.Series, config: Dict) -> Optional[Dict]:
        """
        Исполнить сделки с early stopping

        Returns:
            результат или None (если early stopping)
        """
        trades = []
        position = None
        entry_price = None
        entry_date = None
        entry_signal_strength = 0

        tp = config.get('tp', 0.04)
        ts = config.get('ts', 0.02)

        for date, row in df.iterrows():
            signal = signals.get(date, 0)

            # Early stopping checkpoints
            if len(trades) >= self.early_stop_trades:
                if len(trades) == self.early_stop_trades:
                    metrics = self._calculate_metrics(trades)
                    if metrics['win_rate'] < self.early_stop_wr:
                        logger.debug(f"Early stop: WR {metrics['win_rate']:.2f} < {self.early_stop_wr}")
                        return None
                    if metrics['sharpe'] < self.early_stop_sharpe:
                        logger.debug(f"Early stop: Sharpe {metrics['sharpe']:.2f} < {self.early_stop_sharpe}")
                        return None

            # Логика входа/выхода
            if position is None:
                # Ищем вход
                if signal > 0:
                    position = 'long'
                    entry_price = row['close']
                    entry_date = date
                    entry_signal_strength = signal

            elif position == 'long':
                # Проверяем выход
                exit_signal = False
                exit_price = None
                exit_reason = None

                # Take Profit
                tp_price = entry_price * (1 + tp)
                if row['high'] >= tp_price:
                    exit_price = tp_price
                    exit_signal = True
                    exit_reason = 'tp'

                # Trailing Stop
                ts_price = entry_price * (1 - ts)
                if row['low'] <= ts_price:
                    exit_price = ts_price
                    exit_signal = True
                    exit_reason = 'ts'

                # Сигнал выхода
                if signal < 0:
                    exit_price = row['close']
                    exit_signal = True
                    exit_reason = 'signal'

                # Выход
                if exit_signal:
                    trades.append({
                        'entry_date': entry_date,
                        'exit_date': date,
                        'entry_price': entry_price,
                        'exit_price': exit_price,
                        'reason': exit_reason,
                        'signal_strength': entry_signal_strength
                    })
                    position = None
                    entry_price = None
                    entry_date = None

        if not trades:
            return None

        return self._calculate_metrics(trades)

    def _calculate_metrics(self, trades: List[Dict]) -> Dict:
        """Рассчитать метрики"""
        trades_df = pd.DataFrame(trades)

        trades_df['return'] = (trades_df['exit_price'] - trades_df['entry_price']) / trades_df['entry_price']
        trades_df['hold_days'] = (trades_df['exit_date'] - trades_df['entry_date']).dt.days + 1

        # Общая доходность
        total_return = trades_df['return'].sum()

        # Sharpe Ratio
        if len(trades_df) > 1:
            returns = trades_df['return'].values
            sharpe = np.mean(returns) / np.std(returns) * np.sqrt(252) if np.std(returns) > 0 else 0
        else:
            sharpe = 0

        # Win Rate
        win_rate = (trades_df['return'] > 0).sum() / len(trades_df)

        # Max Drawdown
        cumulative = (1 + trades_df['return']).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = abs(drawdown.min())

        # Profit Factor
        winning = trades_df[trades_df['return'] > 0]['return'].sum()
        losing = abs(trades_df[trades_df['return'] < 0]['return'].sum())
        profit_factor = winning / losing if losing > 0 else 0

        # Avg trade
        avg_trade = trades_df['return'].mean()

        # Best/Worst
        best_trade = trades_df['return'].max()
        worst_trade = trades_df['return'].min()

        # Stability
        stability = 1 - np.std(trades_df['return']) if len(trades_df) > 1 else 1

        return {
            'total_trades': len(trades_df),
            'win_rate': win_rate,
            'return': total_return,
            'sharpe': sharpe,
            'max_drawdown': max_drawdown,
            'profit_factor': profit_factor,
            'avg_trade': avg_trade,
            'best_trade': best_trade,
            'worst_trade': worst_trade,
            'stability': stability,
            'avg_hold_days': trades_df['hold_days'].mean()
        }

    def _apply_costs(self, result: Dict) -> Dict:
        """Применить комиссию и налог"""
        result_copy = result.copy()

        net_multiplier = (1 - self.commission) * (1 - self.tax_rate)

        result_copy['return_gross'] = result['return']
        result_copy['sharpe_gross'] = result['sharpe']
        result_copy['return'] = result['return'] * net_multiplier
        result_copy['sharpe'] = result['sharpe'] * net_multiplier
        result_copy['avg_trade'] = result['avg_trade'] * net_multiplier
        result_copy['is_post_tax'] = True

        return result_copy
