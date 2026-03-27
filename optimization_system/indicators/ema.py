#!/usr/bin/env python3
"""
EMA Crossover Strategy
======================
"""

import pandas as pd
import numpy as np
from typing import Dict
from .base import BaseIndicator, calculate_ema


class EMAIndicator(BaseIndicator):
    """EMA индикатор"""

    def __init__(self):
        super().__init__("ema_crossover")

    def calculate(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Рассчитать EMA crossover сигналы"""
        fast = params.get('fast', 8)
        slow = params.get('slow', 30)

        if fast >= slow:
            return pd.Series(0, index=df.index)

        df_calc = df.copy()
        df_calc['ema_fast'] = calculate_ema(df_calc, fast)
        df_calc['ema_slow'] = calculate_ema(df_calc, slow)

        # Crossover
        df_calc['signal'] = 0
        df_calc.loc[df_calc['ema_fast'] > df_calc['ema_slow'], 'signal'] = 1
        df_calc.loc[df_calc['ema_fast'] < df_calc['ema_slow'], 'signal'] = -1

        # Crossover события
        df_calc['cross_above'] = (df_calc['signal'] == 1) & (df_calc['signal'].shift(1) != 1)
        df_calc['cross_below'] = (df_calc['signal'] == -1) & (df_calc['signal'].shift(1) != -1)

        # Сигналы
        signals = pd.Series(0, index=df.index)
        signals[df_calc['cross_above']] = 1

        return signals

    def generate_signals(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Сгенерировать сигналы"""
        return self.calculate(df, params)


def ema_crossover_strategy(df: pd.DataFrame, config: Dict) -> pd.Series:
    """
    EMA Crossover стратегия

    Args:
        df: данные
        config: параметры {fast, slow}

    Returns:
        Series с сигналами (1=long, 0=cash/exit)
    """
    indicator = EMAIndicator()
    return indicator.generate_signals(df, config)
