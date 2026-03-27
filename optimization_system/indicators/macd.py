#!/usr/bin/env python3
"""
MACD Crossover Strategy
=======================
"""

import pandas as pd
import numpy as np
from typing import Dict
from .base import BaseIndicator


def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """Рассчитать MACD"""
    df_calc = df.copy()

    # EMA для расчета MACD
    ema_fast = df_calc['Close'].ewm(span=fast, adjust=False).mean()
    ema_slow = df_calc['Close'].ewm(span=slow, adjust=False).mean()

    # MACD line
    df_calc['macd'] = ema_fast - ema_slow

    # Signal line
    df_calc['macd_signal'] = df_calc['macd'].ewm(span=signal, adjust=False).mean()

    # Histogram
    df_calc['macd_histogram'] = df_calc['macd'] - df_calc['macd_signal']

    return df_calc[['macd', 'macd_signal', 'macd_histogram']]


class MACDIndicator(BaseIndicator):
    """MACD индикатор"""

    def __init__(self):
        super().__init__("macd_crossover")

    def calculate(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Рассчитать MACD crossover сигналы"""
        fast = params.get('macd_fast', 12)
        slow = params.get('macd_slow', 26)
        signal = params.get('macd_signal', 9)

        df_calc = df.copy()
        macd_data = calculate_macd(df_calc, fast, slow, signal)

        df_calc['macd'] = macd_data['macd']
        df_calc['macd_signal_line'] = macd_data['macd_signal']

        # Crossover
        df_calc['macd_bullish'] = df_calc['macd'] > df_calc['macd_signal_line']
        df_calc['macd_cross_above'] = (
            df_calc['macd_bullish'] &
            (~df_calc['macd_bullish'].shift(1).fillna(False).astype(bool))
        )

        # Сигналы
        signals = pd.Series(0, index=df.index)
        signals[df_calc['macd_cross_above']] = 1

        return signals

    def generate_signals(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Сгенерировать сигналы"""
        return self.calculate(df, params)


def macd_crossover_strategy(df: pd.DataFrame, config: Dict) -> pd.Series:
    """
    MACD Crossover стратегия

    Args:
        df: данные
        config: параметры {macd_fast, macd_slow, macd_signal}

    Returns:
        Series с сигналами
    """
    indicator = MACDIndicator()
    return indicator.generate_signals(df, config)
