#!/usr/bin/env python3
"""
Base Indicator - базовый класс для всех индикаторов
====================================================
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod


class BaseIndicator(ABC):
    """Базовый класс индикатора"""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def calculate(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Рассчитать индикатор"""
        pass

    @abstractmethod
    def generate_signals(self, df: pd.DataFrame, params: Dict) -> pd.Series:
        """Сгенерировать торговые сигналы"""
        pass


def detect_regime(df: pd.DataFrame, window: int = 20) -> str:
    """
    Определить рыночный режим

    Returns:
        'bull', 'bear', or 'ranging'
    """
    if len(df) < window:
        return 'ranging'

    # Price change
    df_copy = df.copy()
    df_copy['returns'] = df_copy['Close'].pct_change()
    df_copy['cum_return'] = (1 + df_copy['returns']).cumprod()

    # Trend
    recent = df_copy.iloc[-window:]
    trend_slope = np.polyfit(range(len(recent)), recent['Close'].values, 1)[0]

    # Volatility
    volatility = recent['returns'].std()

    # Thresholds
    vol_threshold = df_copy['returns'].rolling(window=window*2).std().iloc[-1]

    if abs(trend_slope) < volatility * 0.5:
        return 'ranging'
    elif trend_slope > 0:
        return 'bull'
    else:
        return 'bear'


def calculate_ema(df: pd.DataFrame, period: int) -> pd.Series:
    """Рассчитать EMA"""
    return df['Close'].ewm(span=period, adjust=False).mean()


def calculate_sma(df: pd.DataFrame, period: int) -> pd.Series:
    """Рассчитать SMA"""
    return df['Close'].rolling(window=period).mean()


def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Рассчитать RSI"""
    delta = df['Close'].diff()
    gains = delta.where(delta > 0, 0)
    losses = -delta.where(delta < 0, 0)

    avg_gains = gains.rolling(window=period).mean()
    avg_losses = losses.rolling(window=period).mean()

    rs = avg_gains / avg_losses
    rsi = 100 - (100 / (1 + rs))

    return rsi


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Рассчитать ATR"""
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())

    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr = true_range.rolling(window=period).mean()

    return atr
