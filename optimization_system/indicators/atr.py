#!/usr/bin/env python3
"""
ATR Adaptive Strategy
=====================
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional
from .base import BaseIndicator, calculate_atr, calculate_ema


class ATRIndicator(BaseIndicator):
    """ATR индикатор"""

    def __init__(self):
        super().__init__("atr_adaptive")

    def calculate(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Рассчитать ATR (вспомогательный, не для сигналов)"""
        period = params.get('atr_period', 14)

        df_calc = df.copy()
        atr = calculate_atr(df_calc, period)

        return atr

    def generate_signals(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """
        ATR adaptive стратегия
        Использует ATR для динамического TP/SL
        """
        # Базовая стратегия + ATR адаптация
        base_strategy = params.get('base_strategy', 'ema')

        # Получить базовые сигналы
        if base_strategy == 'ema':
            from .ema import ema_crossover_strategy
            base_signals = ema_crossover_strategy(df, params)
        elif base_strategy == 'sma':
            from .sma import sma_crossover_strategy
            base_signals = sma_crossover_strategy(df, params)
        else:
            return pd.Series(0, index=df.index)

        # ATR используется в backtest engine для адаптивного TP/SL
        return base_signals


def atr_adaptive_strategy(df: pd.DataFrame, config: Dict) -> pd.Series:
    """
    ATR адаптивная стратегия

    ATR используется в backtest для расчета динамического SL
    на основе волатильности инструмента
    """
    indicator = ATRIndicator()
    return indicator.generate_signals(df, config)
