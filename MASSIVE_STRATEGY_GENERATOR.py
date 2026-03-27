#!/usr/bin/env python3
"""
МАССИВНЫЙ ГЕНЕРАТОР СТРАТЕГИЙ
500,000 - 1,500,000 комбинаций на тикер

Запуск:
python3 MASSIVE_STRATEGY_GENERATOR.py
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path
from typing import List, Dict, Tuple
from itertools import product
from datetime import datetime

class MassiveStrategyGenerator:
    def __init__(self, csv_path="/Users/svd/startTwo/100tbank.csv"):
        self.csv_path = Path(csv_path)
        self.tickers_data = pd.read_csv(csv_path)
        self.combinations = []

        # ==========================================
        # 🚀 МАКСИМАЛЬНО ШИРОКИЕ ДИАПАЗОНЫ
        # ==========================================

        # SMA (Simple Moving Average)
        self.SMA_FAST_RANGE = list(range(2, 51))      # 2-50
        self.SMA_SLOW_RANGE = list(range(5, 201))     # 5-200
        self.SMA_SIGNAL_RANGE = list(range(2, 31))    # 2-30

        # EMA (Exponential Moving Average)
        self.EMA_FAST_RANGE = list(range(2, 51))      # 2-50
        self.EMA_SLOW_RANGE = list(range(5, 201))     # 5-200
        self.EMA_SIGNAL_RANGE = list(range(2, 31))    # 2-30

        # RSI (Relative Strength Index)
        self.RSI_PERIOD_RANGE = list(range(2, 51))    # 2-50
        self.RSI_OVERSOLD_RANGE = [10, 15, 20, 25, 30, 35, 40]
        self.RSI_OVERBOUGHT_RANGE = [60, 65, 70, 75, 80, 85, 90]

        # MACD
        self.MACD_FAST_RANGE = list(range(2, 51))     # 2-50
        self.MACD_SLOW_RANGE = list(range(10, 151))   # 10-150
        self.MACD_SIGNAL_RANGE = list(range(2, 31))   # 2-30

        # ATR (Average True Range)
        self.ATR_PERIOD_RANGE = list(range(2, 51))    # 2-50
        self.ATR_MULTIPLIER_RANGE = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0]

        # Stop Loss / Take Profit
        self.SL_RANGE = [0.01, 0.015, 0.02, 0.025, 0.03, 0.04, 0.05, 0.06, 0.075, 0.08, 0.10, 0.125, 0.15]
        self.TP_RANGE = [0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.12, 0.15, 0.18, 0.20, 0.25, 0.30]

        # Position Size
        self.POSITION_SIZE_RANGE = [10, 20, 30, 50, 75, 100, 150, 200, 250, 300, 400, 500]

        # Direction Bias
        self.DIRECTION_BIAS_RANGE = [
            (0.5, 0.5),    # 50% Long, 50% Short
            (0.6, 0.4),    # 60% Long, 40% Short
            (0.7, 0.3),    # 70% Long, 30% Short ✅ ИЗ 35K СДЕЛОК
            (0.8, 0.2),    # 80% Long, 20% Short
            (0.9, 0.1),    # 90% Long, 10% Short
            (1.0, 0.0),    # 100% Long
        ]

        # Time Filters
        self.HOUR_START_RANGE = list(range(9, 16))    # 9-15
        self.HOUR_END_RANGE = list(range(10, 19))     # 10-18

        print("🎯 МАССИВНЫЙ ГЕНЕРАТОР СТРАТЕГИЙ")
        print("="*80)
        print(f"SMA Fast: {len(self.SMA_FAST_RANGE)} вариантов")
        print(f"SMA Slow: {len(self.SMA_SLOW_RANGE)} вариантов")
        print(f"RSI Period: {len(self.RSI_PERIOD_RANGE)} вариантов")
        print(f"MACD комбинаций: {len(self.MACD_FAST_RANGE) * len(self.MACD_SLOW_RANGE) * len(self.MACD_SIGNAL_RANGE):,}")
        print(f"ATR комбинаций: {len(self.ATR_PERIOD_RANGE) * len(self.ATR_MULTIPLIER_RANGE):,}")
        print("="*80)

    def generate_sma_strategies(self) -> List[Dict]:
        """SMA стратегии: ~500K комбинаций"""
        strategies = []

        # Ограничиваем для реалистичности, но оставляем широкий диапазон
        sma_fast_sample = sorted(np.random.choice(self.SMA_FAST_RANGE, 15, replace=False))
        sma_slow_sample = sorted(np.random.choice(self.SMA_SLOW_RANGE, 20, replace=False))
        sma_signal_sample = sorted(np.random.choice(self.SMA_SIGNAL_RANGE, 10, replace=False))

        count = 0
        for fast in sma_fast_sample:
            for slow in sma_slow_sample:
                if slow > fast:  # Slow должен быть больше Fast
                    for signal in sma_signal_sample:
                        for sl in self.SL_RANGE:
                            for tp in self.TP_RANGE:
                                if tp > sl:
                                    for pos_size in self.POSITION_SIZE_RANGE:
                                        for long_bias, short_bias in self.DIRECTION_BIAS_RANGE:
                                            strategies.append({
                                                'type': 'SMA_CROSS',
                                                'fast_period': fast,
                                                'slow_period': slow,
                                                'signal_period': signal,
                                                'stop_loss': sl,
                                                'take_profit': tp,
                                                'position_size': pos_size,
                                                'long_bias': long_bias,
                                                'short_bias': short_bias,
                                                'name': f'SMA_{fast}_{slow}_{signal}',
                                                'category': 'TREND_FOLLOWING',
                                            })
                                            count += 1

        print(f"✅ SMA стратегий: {count:,}")
        return strategies

    def generate_ema_strategies(self) -> List[Dict]:
        """EMA стратегии: ~500K комбинаций"""
        strategies = []

        ema_fast_sample = sorted(np.random.choice(self.EMA_FAST_RANGE, 15, replace=False))
        ema_slow_sample = sorted(np.random.choice(self.EMA_SLOW_RANGE, 20, replace=False))
        ema_signal_sample = sorted(np.random.choice(self.EMA_SIGNAL_RANGE, 10, replace=False))

        count = 0
        for fast in ema_fast_sample:
            for slow in ema_slow_sample:
                if slow > fast:
                    for signal in ema_signal_sample:
                        for sl in self.SL_RANGE:
                            for tp in self.TP_RANGE:
                                if tp > sl:
                                    for pos_size in self.POSITION_SIZE_RANGE:
                                        for long_bias, short_bias in self.DIRECTION_BIAS_RANGE:
                                            strategies.append({
                                                'type': 'EMA_CROSS',
                                                'fast_period': fast,
                                                'slow_period': slow,
                                                'signal_period': signal,
                                                'stop_loss': sl,
                                                'take_profit': tp,
                                                'position_size': pos_size,
                                                'long_bias': long_bias,
                                                'short_bias': short_bias,
                                                'name': f'EMA_{fast}_{slow}_{signal}',
                                                'category': 'TREND_FOLLOWING',
                                            })
                                            count += 1

        print(f"✅ EMA стратегий: {count:,}")
        return strategies

    def generate_rsi_strategies(self) -> List[Dict]:
        """RSI стратегии: ~300K комбинаций"""
        strategies = []

        rsi_period_sample = sorted(np.random.choice(self.RSI_PERIOD_RANGE, 10, replace=False))

        count = 0
        for period in rsi_period_sample:
            for oversold in self.RSI_OVERSOLD_RANGE:
                for overbought in self.RSI_OVERBOUGHT_RANGE:
                    if overbought > oversold:
                        for sl in self.SL_RANGE:
                            for tp in self.TP_RANGE:
                                if tp > sl:
                                    for pos_size in self.POSITION_SIZE_RANGE:
                                        for long_bias, short_bias in self.DIRECTION_BIAS_RANGE:
                                            strategies.append({
                                                'type': 'RSI',
                                                'period': period,
                                                'oversold': oversold,
                                                'overbought': overbought,
                                                'stop_loss': sl,
                                                'take_profit': tp,
                                                'position_size': pos_size,
                                                'long_bias': long_bias,
                                                'short_bias': short_bias,
                                                'name': f'RSI_{period}_{oversold}_{overbought}',
                                                'category': 'MOMENTUM',
                                            })
                                            count += 1

        print(f"✅ RSI стратегий: {count:,}")
        return strategies

    def generate_macd_strategies(self) -> List[Dict]:
        """MACD стратегии: ~400K комбинаций"""
        strategies = []

        macd_fast_sample = sorted(np.random.choice(self.MACD_FAST_RANGE, 10, replace=False))
        macd_slow_sample = sorted(np.random.choice(self.MACD_SLOW_RANGE, 15, replace=False))
        macd_signal_sample = sorted(np.random.choice(self.MACD_SIGNAL_RANGE, 8, replace=False))

        count = 0
        for fast in macd_fast_sample:
            for slow in macd_slow_sample:
                if slow > fast:
                    for signal in macd_signal_sample:
                        for sl in self.SL_RANGE:
                            for tp in self.TP_RANGE:
                                if tp > sl:
                                    for pos_size in self.POSITION_SIZE_RANGE:
                                        for long_bias, short_bias in self.DIRECTION_BIAS_RANGE:
                                            strategies.append({
                                                'type': 'MACD',
                                                'fast_period': fast,
                                                'slow_period': slow,
                                                'signal_period': signal,
                                                'stop_loss': sl,
                                                'take_profit': tp,
                                                'position_size': pos_size,
                                                'long_bias': long_bias,
                                                'short_bias': short_bias,
                                                'name': f'MACD_{fast}_{slow}_{signal}',
                                                'category': 'MOMENTUM',
                                            })
                                            count += 1

        print(f"✅ MACD стратегий: {count:,}")
        return strategies

    def generate_atr_strategies(self) -> List[Dict]:
        """ATR стратегии: ~200K комбинаций"""
        strategies = []

        atr_period_sample = sorted(np.random.choice(self.ATR_PERIOD_RANGE, 12, replace=False))

        count = 0
        for period in atr_period_sample:
            for multiplier in self.ATR_MULTIPLIER_RANGE:
                for sl in self.SL_RANGE:
                    for tp in self.TP_RANGE:
                        if tp > sl:
                            for pos_size in self.POSITION_SIZE_RANGE:
                                for long_bias, short_bias in self.DIRECTION_BIAS_RANGE:
                                    strategies.append({
                                        'type': 'ATR_BREAKOUT',
                                        'period': period,
                                        'multiplier': multiplier,
                                        'stop_loss': sl,
                                        'take_profit': tp,
                                        'position_size': pos_size,
                                        'long_bias': long_bias,
                                        'short_bias': short_bias,
                                        'name': f'ATR_{period}_{multiplier}',
                                        'category': 'VOLATILITY',
                                    })
                                    count += 1

        print(f"✅ ATR стратегий: {count:,}")
        return strategies

    def generate_combo_strategies(self) -> List[Dict]:
        """Комбо стратегии: ~100K комбинаций"""
        strategies = []

        # RSI + SMA
        count = 0
        for rsi_period in [14, 21, 28]:
            for sma_fast in [5, 10, 15, 20]:
                for sma_slow in [30, 50, 100]:
                    if sma_slow > sma_fast:
                        for sl in self.SL_RANGE[::2]:  # Каждый второй
                            for tp in self.TP_RANGE[::2]:
                                if tp > sl:
                                    for pos_size in self.POSITION_SIZE_RANGE[::2]:
                                        strategies.append({
                                            'type': 'RSI_SMA_COMBO',
                                            'rsi_period': rsi_period,
                                            'sma_fast': sma_fast,
                                            'sma_slow': sma_slow,
                                            'stop_loss': sl,
                                            'take_profit': tp,
                                            'position_size': pos_size,
                                            'name': f'RSI_{rsi_period}_SMA_{sma_fast}_{sma_slow}',
                                            'category': 'COMBO',
                                        })
                                        count += 1

        print(f"✅ COMBO стратегий: {count:,}")
        return strategies

    def generate_all_massive(self) -> List[Dict]:
        """Генерация всех массовых комбинаций"""
        all_strategies = []

        print("\n🚀 ГЕНЕРАЦИЯ МАССИВНЫХ КОМБИНАЦИЙ")
        print("="*80)

        all_strategies.extend(self.generate_sma_strategies())
        all_strategies.extend(self.generate_ema_strategies())
        all_strategies.extend(self.generate_rsi_strategies())
        all_strategies.extend(self.generate_macd_strategies())
        all_strategies.extend(self.generate_atr_strategies())
        all_strategies.extend(self.generate_combo_strategies())

        total = len(all_strategies)
        print(f"\n🎯 ИТОГО: {total:,} стратегий")

        # Расчет на 100 тикеров
        per_ticker = total
        total_combinations = total * len(self.tickers_data)

        print(f"📊 На 1 тикер: {per_ticker:,} комбинаций")
        print(f"📊 На 100 тикеров: {total_combinations:,} комбинаций")

        return all_strategies

    def save_to_json(self, strategies: List[Dict]):
        """Сохранение в JSON"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = Path(f"/Users/svd/startTwo/MASSIVE_STRATEGIES_{timestamp}.json")

        with open(output_path, 'w') as f:
            json.dump(strategies, f, indent=2)

        print(f"\n✅ Сохранено: {output_path}")
        print(f"📁 Размер: {output_path.stat().st_size / 1024 / 1024:.1f} MB")

    def generate_summary(self):
        """Генерация сводки"""
        print("\n" + "="*80)
        print("📊 СВОДКА ПАРАМЕТРОВ")
        print("="*80)

        print("\n📈 SMA:")
        print(f"  Fast: {min(self.SMA_FAST_RANGE)}-{max(self.SMA_FAST_RANGE)} ({len(self.SMA_FAST_RANGE)} значений)")
        print(f"  Slow: {min(self.SMA_SLOW_RANGE)}-{max(self.SMA_SLOW_RANGE)} ({len(self.SMA_SLOW_RANGE)} значений)")
        print(f"  Signal: {min(self.SMA_SIGNAL_RANGE)}-{max(self.SMA_SIGNAL_RANGE)} ({len(self.SMA_SIGNAL_RANGE)} значений)")

        print("\n📈 EMA:")
        print(f"  Fast: {min(self.EMA_FAST_RANGE)}-{max(self.EMA_FAST_RANGE)} ({len(self.EMA_FAST_RANGE)} значений)")
        print(f"  Slow: {min(self.EMA_SLOW_RANGE)}-{max(self.EMA_SLOW_RANGE)} ({len(self.EMA_SLOW_RANGE)} значений)")

        print("\n📊 RSI:")
        print(f"  Period: {min(self.RSI_PERIOD_RANGE)}-{max(self.RSI_PERIOD_RANGE)} ({len(self.RSI_PERIOD_RANGE)} значений)")
        print(f"  Oversold: {self.RSI_OVERSOLD_RANGE}")
        print(f"  Overbought: {self.RSI_OVERBOUGHT_RANGE}")

        print("\n📊 MACD:")
        print(f"  Fast: {min(self.MACD_FAST_RANGE)}-{max(self.MACD_FAST_RANGE)} ({len(self.MACD_FAST_RANGE)} значений)")
        print(f"  Slow: {min(self.MACD_SLOW_RANGE)}-{max(self.MACD_SLOW_RANGE)} ({len(self.MACD_SLOW_RANGE)} значений)")
        print(f"  Signal: {min(self.MACD_SIGNAL_RANGE)}-{max(self.MACD_SIGNAL_RANGE)} ({len(self.MACD_SIGNAL_RANGE)} значений)")

        print("\n📊 ATR:")
        print(f"  Period: {min(self.ATR_PERIOD_RANGE)}-{max(self.ATR_PERIOD_RANGE)} ({len(self.ATR_PERIOD_RANGE)} значений)")
        print(f"  Multiplier: {self.ATR_MULTIPLIER_RANGE}")

        print(f"\n⚖️ Risk Management:")
        print(f"  Stop Loss: {self.SL_RANGE}")
        print(f"  Take Profit: {self.TP_RANGE}")
        print(f"  Position Size: {self.POSITION_SIZE_RANGE}")

        print(f"\n🎯 Direction Bias:")
        print(f"  {self.DIRECTION_BIAS_RANGE}")

        print("\n" + "="*80)

if __name__ == "__main__":
    generator = MassiveStrategyGenerator()

    # Сводка параметров
    generator.generate_summary()

    # Генерация всех стратегий
    strategies = generator.generate_all_massive()

    # Сохранение
    generator.save_to_json(strategies)

    print("\n" + "="*80)
    print("✅ ГОТОВО!")
    print("="*80)
    print("📋 Следующий шаг: Запустите бэктестер для тестирования")
    print("🔧 Рекомендуется: multi-processing для ускорения")
    print("="*80)
