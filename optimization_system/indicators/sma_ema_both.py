#!/usr/bin/env python3
"""
SMA + EMA Both Confirm Strategy
================================
Оба индикатора должны подтверждать тренд
"""

import pandas as pd
import numpy as np
from typing import Dict
from .base import BaseIndicator, calculate_sma, calculate_ema


class SMAEMABothIndicator(BaseIndicator):
    """SMA + EMA Both Confirm индикатор"""

    def __init__(self):
        super().__init__("sma_ema_both")

    def calculate(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Рассчитать both confirm сигналы"""
        sma_fast = params.get('sma_fast', 10)
        sma_slow = params.get('sma_slow', 40)
        ema_fast = params.get('ema_fast', 8)
        ema_slow = params.get('ema_slow', 30)

        if sma_fast >= sma_slow or ema_fast >= ema_slow:
            return pd.Series(0, index=df.index)

        df_calc = df.copy()

        # SMA
        df_calc['sma_fast'] = calculate_sma(df_calc, sma_fast)
        df_calc['sma_slow'] = calculate_sma(df_calc, sma_slow)
        df_calc['sma_signal'] = 0
        df_calc.loc[df_calc['sma_fast'] > df_calc['sma_slow'], 'sma_signal'] = 1
        df_calc.loc[df_calc['sma_fast'] < df_calc['sma_slow'], 'sma_signal'] = -1

        # EMA
        df_calc['ema_fast'] = calculate_ema(df_calc, ema_fast)
        df_calc['ema_slow'] = calculate_ema(df_calc, ema_slow)
        df_calc['ema_signal'] = 0
        df_calc.loc[df_calc['ema_fast'] > df_calc['ema_slow'], 'ema_signal'] = 1
        df_calc.loc[df_calc['ema_fast'] < df_calc['ema_slow'], 'ema_signal'] = -1

        # Crossover события
        df_calc['sma_cross_above'] = (df_calc['sma_signal'] == 1) & (df_calc['sma_signal'].shift(1) != 1)
        df_calc['ema_cross_above'] = (df_calc['ema_signal'] == 1) & (df_calc['ema_signal'].shift(1) != 1)

        # Both confirm - нужны оба crossover одновременно или в течение 1 бара
        df_calc['both_cross'] = df_calc['sma_cross_above'] & df_calc['ema_cross_above']

        # Альтернатива: оба в тренте (не обязательно crossover одновременно)
        df_calc['both_trend'] = (df_calc['sma_signal'] == 1) & (df_calc['ema_signal'] == 1)

        # Сигналы
        signals = pd.Series(0, index=df.index)
        signals[df_calc['both_cross'] | df_calc['both_trend']] = 1

        return signals

    def generate_signals(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Сгенерировать сигналы"""
        return self.calculate(df, params)


def sma_ema_both_strategy(df: pd.DataFrame, config: Dict) -> pd.Series:
    """
    SMA + EMA Both Confirm стратегия

    Args:
        df: данные
        config: параметры {sma_fast, sma_slow, ema_fast, ema_slow}

    Returns:
        Series с сигналами (1=long, 0=cash/exit)
    """
    indicator = SMAEMABothIndicator()
    return indicator.generate_signals(df, config)
