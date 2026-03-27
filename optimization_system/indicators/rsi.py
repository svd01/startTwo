#!/usr/bin/env python3
"""
RSI Strategy
============
"""

import pandas as pd
import numpy as np
from typing import Dict
from .base import BaseIndicator, calculate_rsi, calculate_ema


class RSIIndicator(BaseIndicator):
    """RSI индикатор"""

    def __init__(self):
        super().__init__("rsi")

    def calculate(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Рассчитать RSI сигналы"""
        period = params.get('period', 14)
        oversold = params.get('oversold', 30)
        overbought = params.get('overbought', 70)

        df_calc = df.copy()
        df_calc['rsi'] = calculate_rsi(df_calc, period)

        # Сигналы: покупаем когда RSI выходит из oversold
        df_calc['rsi_oversold'] = df_calc['rsi'] < oversold
        df_calc['rsi_exit_oversold'] = df_calc['rsi_oversold'] & (~df_calc['rsi_oversold'].shift(1).fillna(False).astype(bool))

        # Сигналы
        signals = pd.Series(0, index=df.index)
        signals[df_calc['rsi_exit_oversold']] = 1

        return signals

    def generate_signals(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Сгенерировать сигналы"""
        return self.calculate(df, params)


def rsi_ema_strategy(df: pd.DataFrame, config: Dict) -> pd.Series:
    """
    RSI + EMA комбо стратегия

    Args:
        df: данные
        config: параметры {rsi_period, rsi_oversold, ema_fast, ema_slow}

    Returns:
        Series с сигналами
    """
    rsi_period = config.get('rsi_period', 14)
    oversold = config.get('oversold', 30)
    ema_fast = config.get('ema_fast', 8)
    ema_slow = config.get('ema_slow', 30)

    df_calc = df.copy()

    # RSI
    df_calc['rsi'] = calculate_rsi(df_calc, rsi_period)
    df_calc['rsi_signal'] = df_calc['rsi'] < oversold

    # EMA trend filter
    df_calc['ema_fast'] = calculate_ema(df_calc, ema_fast)
    df_calc['ema_slow'] = calculate_ema(df_calc, ema_slow)
    df_calc['ema_trend'] = df_calc['ema_fast'] > df_calc['ema_slow']

    # Сигналы: RSI oversold + EMA uptrend
    signals = pd.Series(0, index=df.index)
    signals[df_calc['rsi_signal'] & df_calc['ema_trend']] = 1

    return signals


def rsi_sma_strategy(df: pd.DataFrame, config: Dict) -> pd.Series:
    """RSI + SMA комбо стратегия"""
    rsi_period = config.get('rsi_period', 14)
    oversold = config.get('oversold', 30)
    sma_fast = config.get('sma_fast', 10)
    sma_slow = config.get('sma_slow', 40)

    df_calc = df.copy()

    # RSI
    df_calc['rsi'] = calculate_rsi(df_calc, rsi_period)
    df_calc['rsi_signal'] = df_calc['rsi'] < oversold

    # SMA trend filter
    df_calc['sma_fast'] = calculate_sma(df_calc, sma_fast)
    df_calc['sma_slow'] = calculate_sma(df_calc, sma_slow)
    df_calc['sma_trend'] = df_calc['sma_fast'] > df_calc['sma_slow']

    # Сигналы
    signals = pd.Series(0, index=df.index)
    signals[df_calc['rsi_signal'] & df_calc['sma_trend']] = 1

    return signals


def rsi_strategy(df: pd.DataFrame, config: Dict) -> pd.Series:
    """Базовая RSI стратегия"""
    indicator = RSIIndicator()
    return indicator.generate_signals(df, config)
