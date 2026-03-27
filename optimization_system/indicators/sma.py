#!/usr/bin/env python3
"""
SMA Crossover Strategy
======================
"""

import pandas as pd
import numpy as np
from typing import Dict
from .base import BaseIndicator, calculate_sma


class SMAIndicator(BaseIndicator):
    """SMA индикатор"""

    def __init__(self):
        super().__init__("sma_crossover")

    def calculate(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Рассчитать SMA crossover сигналы"""
        fast = params.get('fast', 10)
        slow = params.get('slow', 30)

        if fast >= slow:
            return pd.Series(0, index=df.index)

        df_calc = df.copy()
        df_calc['sma_fast'] = calculate_sma(df_calc, fast)
        df_calc['sma_slow'] = calculate_sma(df_calc, slow)

        # Crossover
        df_calc['signal'] = 0
        df_calc.loc[df_calc['sma_fast'] > df_calc['sma_slow'], 'signal'] = 1
        df_calc.loc[df_calc['sma_fast'] < df_calc['sma_slow'], 'signal'] = -1

        # Crossover события
        df_calc['cross_above'] = (df_calc['signal'] == 1) & (df_calc['signal'].shift(1) != 1)
        df_calc['cross_below'] = (df_calc['signal'] == -1) & (df_calc['signal'].shift(1) != -1)

        # Сигналы: 1 на входе, 0 иначе
        signals = pd.Series(0, index=df.index)
        signals[df_calc['cross_above']] = 1

        return signals

    def generate_signals(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Сгенерировать сигналы"""
        return self.calculate(df, params)


def sma_crossover_strategy(df: pd.DataFrame, config: Dict) -> pd.Series:
    """
    SMA Crossover стратегия

    Args:
        df: данные
        config: параметры {fast, slow}

    Returns:
        Series с сигналами (1=long, 0=cash/exit)
    """
    indicator = SMAIndicator()
    return indicator.generate_signals(df, config)
