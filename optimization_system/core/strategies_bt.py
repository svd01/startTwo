#!/usr/bin/env python3
"""
All Strategies для backtesting.py (ИСПРАВЛЕННЫЕ)
======================================================
Исправлена ошибка с lambda аргументами
"""

from backtesting import Strategy
from backtesting.lib import crossover, resample_apply
import pandas as pd
import numpy as np


def RSI(values, period=14):
    """
    Вычислить RSI используя numpy
    """
    # Convert to numpy array if needed
    values = np.asarray(values)

    # Calculate price changes
    deltas = np.diff(values)

    # Separate gains and losses
    seed = deltas[:period+1]
    up = seed[seed >= 0].sum()/period
    down = -seed[seed < 0].sum()/period

    # Initialize arrays
    rs = np.zeros_like(values)
    rs[:period] = 100.0 - 100.0 / (1.0 + up/down if down != 0 else 1.0)

    # Calculate RSI for remaining values
    for i in range(period, len(values)):
        change = deltas[i - 1]

        if change > 0:
            upval = change
            downval = 0.0
        else:
            upval = 0.0
            downval = -change

        up = (up * (period - 1) + upval) / period
        down = (down * (period - 1) + downval) / period

        rs[i] = 100.0 - 100.0 / (1.0 + up/down if down != 0 else 1.0)

    return rs


# =============================================================================
# ЛОНГ СТРАТЕГИИ
# =============================================================================

class EMACrossStrategy(Strategy):
    """EMA Crossover - LONG"""
    fast = 10
    slow = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        # ПРАВИЛЬНАЯ реализация для backtesting.py - конвертируем numpy array в pandas Series
        self.fast_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.fast), adjust=False).mean().values)
        self.slow_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.slow), adjust=False).mean().values)

    def next(self):
        if crossover(self.fast_ma, self.slow_ma):
            self.buy(size=0.95, sl=self.data.Close[-1] * (1 - self.sl_pct),
                    tp=self.data.Close[-1] * (1 + self.tp_pct))


class SMACrossStrategy(Strategy):
    """SMA Crossover - LONG"""
    fast = 10
    slow = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.fast_ma = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.fast), min_periods=1).mean().values)
        self.slow_ma = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.slow), min_periods=1).mean().values)

    def next(self):
        if crossover(self.fast_ma, self.slow_ma):
            self.buy(size=0.95, sl=self.data.Close[-1] * (1 - self.sl_pct),
                    tp=self.data.Close[-1] * (1 + self.tp_pct))


class SMAEMABothStrategy(Strategy):
    """SMA + EMA Both Confirm - LONG"""
    sma_fast = 10
    sma_slow = 30
    ema_fast = 10
    ema_slow = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.sma_fast_ma = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.sma_fast), min_periods=1).mean().values)
        self.sma_slow_ma = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.sma_slow), min_periods=1).mean().values)
        self.ema_fast_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.ema_fast), adjust=False).mean().values)
        self.ema_slow_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.ema_slow), adjust=False).mean().values)

    def next(self):
        if (crossover(self.sma_fast_ma, self.sma_slow_ma) and
            crossover(self.ema_fast_ma, self.ema_slow_ma)):
            self.buy(size=0.95, sl=self.data.Close[-1] * (1 - self.sl_pct),
                    tp=self.data.Close[-1] * (1 + self.tp_pct))


class RSIStrategy(Strategy):
    """RSI Oversold - LONG"""
    rsi_period = 14
    rsi_oversold = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.rsi = self.I(lambda: RSI(self.data.Close, int(self.rsi_period)), name='rsi')

    def next(self):
        if self.rsi[-1] < self.rsi_oversold:
            self.buy(size=0.95, sl=self.data.Close[-1] * (1 - self.sl_pct),
                    tp=self.data.Close[-1] * (1 + self.tp_pct))


class MACDStrategy(Strategy):
    """MACD Crossover - LONG"""
    macd_fast = 12
    macd_slow = 26
    macd_signal = 9
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.macd = self.I(
            lambda: (
                pd.Series(self.data.Close).ewm(span=int(self.macd_fast), adjust=False).mean() -
                pd.Series(self.data.Close).ewm(span=int(self.macd_slow), adjust=False).mean()
            ).values,
            name='macd'
        )
        self.macd_signal = self.I(lambda: pd.Series(self.macd).ewm(span=int(self.macd_signal), adjust=False).mean().values)

    def next(self):
        if crossover(self.macd, self.macd_signal):
            self.buy(size=0.95, sl=self.data.Close[-1] * (1 - self.sl_pct),
                    tp=self.data.Close[-1] * (1 + self.tp_pct))


# =============================================================================
# ШОРТ СТРАТЕГИИ
# =============================================================================

class EMACrossShortStrategy(Strategy):
    """EMA Crossover - SHORT"""
    fast = 10
    slow = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.fast_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.fast), adjust=False).mean().values)
        self.slow_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.slow), adjust=False).mean().values)

    def next(self):
        # Обратный кроссовер для шорта
        if crossover(self.slow_ma, self.fast_ma):
            self.sell(size=0.95, sl=self.data.Close[-1] * (1 + self.sl_pct),
                     tp=self.data.Close[-1] * (1 - self.tp_pct))


class SMACrossShortStrategy(Strategy):
    """SMA Crossover - SHORT"""
    fast = 10
    slow = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.fast_ma = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.fast), min_periods=1).mean().values)
        self.slow_ma = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.slow), min_periods=1).mean().values)

    def next(self):
        # Обратный кроссовер для шорта
        if crossover(self.slow_ma, self.fast_ma):
            self.sell(size=0.95, sl=self.data.Close[-1] * (1 + self.sl_pct),
                     tp=self.data.Close[-1] * (1 - self.tp_pct))


class SMAEMABothShortStrategy(Strategy):
    """SMA + EMA Both Confirm - SHORT"""
    sma_fast = 10
    sma_slow = 30
    ema_fast = 10
    ema_slow = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.sma_fast_ma = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.sma_fast), min_periods=1).mean().values)
        self.sma_slow_ma = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.sma_slow), min_periods=1).mean().values)
        self.ema_fast_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.ema_fast), adjust=False).mean().values)
        self.ema_slow_ma = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.ema_slow), adjust=False).mean().values)

    def next(self):
        # Оба обратных кроссовера для шорта
        if (crossover(self.sma_slow_ma, self.sma_fast_ma) and
            crossover(self.ema_slow_ma, self.ema_fast_ma)):
            self.sell(size=0.95, sl=self.data.Close[-1] * (1 + self.sl_pct),
                     tp=self.data.Close[-1] * (1 - self.tp_pct))


class RSIShortStrategy(Strategy):
    """RSI Overbought - SHORT"""
    rsi_period = 14
    rsi_overbought = 70
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.rsi = self.I(lambda: RSI(self.data.Close, int(self.rsi_period)), name='rsi')

    def next(self):
        # Шорт при перекупленности
        if self.rsi[-1] > self.rsi_overbought:
            self.sell(size=0.95, sl=self.data.Close[-1] * (1 + self.sl_pct),
                     tp=self.data.Close[-1] * (1 - self.tp_pct))


class MACDShortStrategy(Strategy):
    """MACD Crossover - SHORT"""
    macd_fast = 12
    macd_slow = 26
    macd_signal = 9
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.macd = self.I(
            lambda: (
                pd.Series(self.data.Close).ewm(span=int(self.macd_fast), adjust=False).mean() -
                pd.Series(self.data.Close).ewm(span=int(self.macd_slow), adjust=False).mean()
            ).values,
            name='macd'
        )
        self.macd_signal = self.I(lambda: pd.Series(self.macd).ewm(span=int(self.macd_signal), adjust=False).mean().values)

    def next(self):
        # Обратный кроссовер для шорта
        if crossover(self.macd_signal, self.macd):
            self.sell(size=0.95, sl=self.data.Close[-1] * (1 + self.sl_pct),
                     tp=self.data.Close[-1] * (1 - self.tp_pct))


class BollingerBandsShortStrategy(Strategy):
    """Bollinger Bands - SHORT (новая 6-я стратегия)"""
    period = 20
    std_dev = 2
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.sma = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.period), min_periods=1).mean().values)
        self.std = self.I(lambda: pd.Series(self.data.Close).rolling(window=int(self.period), min_periods=1).std().values)
        self.upper = self.I(lambda: self.sma + self.std * float(self.std_dev))
        self.lower = self.I(lambda: self.sma - self.std * float(self.std_dev))

    def next(self):
        # Шорт когда цена пробивает верхнюю полосу
        if self.data.Close[-1] > self.upper[-1]:
            self.sell(size=0.95, sl=self.data.Close[-1] * (1 + self.sl_pct),
                     tp=self.data.Close[-1] * (1 - self.tp_pct))


# =============================================================================
# КАРТА СТРАТЕГИЙ
# =============================================================================

STRATEGIES_BT = {
    # ЛОНГ стратегии (5)
    'ema_long': EMACrossStrategy,
    'sma_long': SMACrossStrategy,
    'sma_ema_long': SMAEMABothStrategy,
    'rsi_long': RSIStrategy,
    'macd_long': MACDStrategy,

    # ШОРТ стратегии (6)
    'ema_short': EMACrossShortStrategy,
    'sma_short': SMACrossShortStrategy,
    'sma_ema_short': SMAEMABothShortStrategy,
    'rsi_short': RSIShortStrategy,
    'macd_short': MACDShortStrategy,
    'bbands_short': BollingerBandsShortStrategy,
}
