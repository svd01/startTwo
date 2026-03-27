#!/usr/bin/env python3
"""
ГЕНЕРАТОР ОПТИМИЗИРОВАННЫХ СТРАТЕГИЙ 2.0
На основе 35,000+ сделок + 100 тикеров MOEX

Запуск:
python3 strategy_generator_optimized.py
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import List, Dict, Tuple
import sqlite3

class StrategyGenerator:
    def __init__(self, csv_path="/Users/svd/startTwo/100tbank.csv"):
        self.csv_path = Path(csv_path)
        self.tickers_data = self.load_tickers()
        self.strategies = []

        # Условия фильтрации (из инсайтов 35K+ сделок)
        self.FILTERS = {
            'min_trades': 20,
            'win_rate_min': 0.45,
            'max_drawdown': 0.15,
            'profit_factor': 1.2,
            'consecutive_wins_min': 2,
            'max_consecutive_losses': 3,
            'pnl_per_trade_min': 2.0,
        }

        # Скоринговые веса
        self.SCORING_WEIGHTS = {
            'win_rate': 0.30,
            'profit_factor': 0.20,
            'avg_pnl': 0.15,
            'max_drawdown': 0.15,
            'consistency': 0.10,
            'sharpe': 0.10,
        }

    def load_tickers(self) -> pd.DataFrame:
        """Загрузка тикеров с фильтрацией"""
        df = pd.read_csv(self.csv_path)

        # Фильтр ликвидности (>50M₽ в день)
        df = df[df['avg_daily_volume_rub'] > 50_000_000].copy()

        # Фильтр волатильности (5% - 40%)
        df = df[
            (df['csv_volatility_30d'] >= 0.05) &
            (df['csv_volatility_30d'] <= 0.40)
        ].copy()

        print(f"✅ Загружено {len(df)} ликвидных тикеров")
        return df

    def generate_ma_strategies(self) -> List[Dict]:
        """Генерация Moving Average стратегий"""
        strategies = []

        # EMA пары
        ema_pairs = [
            ('EMA', 3, 12),   # ✅ ЛУЧШАЯ
            ('EMA', 5, 20),
            ('EMA', 8, 21),
            ('EMA', 12, 26),
            ('EMA', 20, 50),
        ]

        # SMA пары
        sma_pairs = [
            ('SMA', 5, 15),
            ('SMA', 10, 30),
            ('SMA', 15, 60),
        ]

        # Triple MA
        triple_ma = [
            ('EMA', 3, 12, 26),
            ('SMA', 5, 10, 20),
        ]

        for fast, slow in ema_pairs:
            strategies.append({
                'type': 'MA_CROSS',
                'ma_type': 'EMA',
                'fast': fast,
                'slow': slow,
                'name': f'EMA_{fast}_{slow}',
                'category': 'TREND_FOLLOWING',
            })

        for fast, slow in sma_pairs:
            strategies.append({
                'type': 'MA_CROSS',
                'ma_type': 'SMA',
                'fast': fast,
                'slow': slow,
                'name': f'SMA_{fast}_{slow}',
                'category': 'TREND_FOLLOWING',
            })

        for short, mid, long in triple_ma:
            strategies.append({
                'type': 'TRIPLE_MA',
                'ma_type': 'EMA' if 'EMA' in [short, mid, long] else 'SMA',
                'short': short,
                'mid': mid,
                'long': long,
                'name': f'TRIPLE_{short}_{mid}_{long}',
                'category': 'TREND_FOLLOWING',
            })

        print(f"✅ Сгенерировано {len(strategies)} MA стратегий")
        return strategies

    def generate_momentum_strategies(self) -> List[Dict]:
        """Генерация Momentum стратегий"""
        strategies = []

        # RSI
        for period in [14, 21]:
            for oversold, overbought in [(30, 70), (25, 75), (20, 80)]:
                strategies.append({
                    'type': 'RSI',
                    'period': period,
                    'oversold': oversold,
                    'overbought': overbought,
                    'name': f'RSI_{period}_{oversold}_{overbought}',
                    'category': 'MOMENTUM',
                })

        # MACD
        for fast, slow, signal in [(12, 26, 9), (5, 35, 5)]:
            strategies.append({
                'type': 'MACD',
                'fast': fast,
                'slow': slow,
                'signal': signal,
                'name': f'MACD_{fast}_{slow}_{signal}',
                'category': 'MOMENTUM',
            })

        # Stochastic
        for k, d in [(14, 3), (21, 5)]:
            strategies.append({
                'type': 'STOCHASTIC',
                'k_period': k,
                'd_period': d,
                'name': f'STOCH_{k}_{d}',
                'category': 'MOMENTUM',
            })

        print(f"✅ Сгенерировано {len(strategies)} Momentum стратегий")
        return strategies

    def generate_price_action_strategies(self) -> List[Dict]:
        """Генерация Price Action стратегий"""
        strategies = []

        # Breakout
        for period in [20, 50]:
            for threshold in [0.01, 0.02, 0.03]:
                strategies.append({
                    'type': 'BREAKOUT',
                    'period': period,
                    'threshold': threshold,
                    'name': f'BREAKOUT_{period}_{int(threshold*100)}',
                    'category': 'PRICE_ACTION',
                })

        # Reversal
        for period in [5, 10]:
            for threshold in [0.01, 0.015, 0.02]:
                strategies.append({
                    'type': 'REVERSAL',
                    'period': period,
                    'threshold': threshold,
                    'name': f'REVERSAL_{period}_{int(threshold*1000)}',
                    'category': 'PRICE_ACTION',
                })

        print(f"✅ Сгенерировано {len(strategies)} Price Action стратегий")
        return strategies

    def generate_volatility_strategies(self) -> List[Dict]:
        """Генерация Volatility стратегий"""
        strategies = []

        # ATR Breakout
        for period in [14, 21]:
            for multiplier in [1.0, 1.5, 2.0]:
                strategies.append({
                    'type': 'ATR_BREAKOUT',
                    'period': period,
                    'multiplier': multiplier,
                    'name': f'ATR_{period}_{multiplier}',
                    'category': 'VOLATILITY',
                })

        # Bollinger Bands
        for period in [20, 50]:
            for std in [1.5, 2.0, 2.5]:
                strategies.append({
                    'type': 'BOLLINGER',
                    'period': period,
                    'std': std,
                    'name': f'BB_{period}_{std}',
                    'category': 'VOLATILITY',
                })

        print(f"✅ Сгенерировано {len(strategies)} Volatility стратегий")
        return strategies

    def get_sl_tp_for_volatility(self, volatility: float) -> Dict:
        """Адаптивный SL/TP на основе волатильности"""
        if volatility < 0.10:
            return {'sl': 0.03, 'tp': 0.08, 'rr': 2.67}
        elif volatility < 0.20:
            return {'sl': 0.05, 'tp': 0.12, 'rr': 2.40}  # ✅ ОПТИМУМ
        elif volatility < 0.30:
            return {'sl': 0.07, 'tp': 0.15, 'rr': 2.14}
        else:
            return {'sl': 0.10, 'tp': 0.20, 'rr': 2.00}

    def get_position_size_for_liquidity(self, volume_rub: float) -> Dict:
        """Адаптивный размер позиции на основе ликвидности"""
        if volume_rub > 10_000_000_000:  # SBER, ROSN
            return {'min': 100, 'optimal': 200, 'max': 500}
        elif volume_rub > 1_000_000_000:  # 2-й эшелон
            return {'min': 50, 'optimal': 100, 'max': 200}
        elif volume_rub > 100_000_000:  # Средняя
            return {'min': 20, 'optimal': 50, 'max': 100}
        else:  # Малая ликвидность
            return {'min': 10, 'optimal': 20, 'max': 50}

    def generate_all_strategies(self) -> List[Dict]:
        """Генерация всех стратегий"""
        all_strategies = []

        all_strategies.extend(self.generate_ma_strategies())
        all_strategies.extend(self.generate_momentum_strategies())
        all_strategies.extend(self.generate_price_action_strategies())
        all_strategies.extend(self.generate_volatility_strategies())

        # Добавить параметры для каждой стратегии
        for strategy in all_strategies:
            # Direction bias (Long приоритет)
            strategy['direction_bias'] = {
                'long': 0.70,
                'short': 0.30,
            }

            # Frequency (LOW - для снижения комиссий)
            strategy['frequency_seconds'] = 300  # 5 минут

        print(f"\n🎯 ИТОГО: {len(all_strategies)} стратегий сгенерировано")
        return all_strategies

    def apply_filters(self, strategy_results: pd.DataFrame) -> pd.DataFrame:
        """Применение фильтров (из инсайтов 35K+ сделок)"""
        print("\n🔍 Применение фильтров...")

        initial_count = len(strategy_results)

        # Фильтр 1: Минимум сделок
        filtered = strategy_results[
            strategy_results['total_trades'] >= self.FILTERS['min_trades']
        ].copy()
        print(f"  Min {self.FILTERS['min_trades']} сделок: {len(filtered)}/{initial_count}")

        # Фильтр 2: Win Rate (ГЛАВНЫЙ ПРЕДИКТОР!)
        filtered = filtered[
            filtered['win_rate'] >= self.FILTERS['win_rate_min']
        ].copy()
        print(f"  Win Rate >= {self.FILTERS['win_rate_min']*100}%: {len(filtered)}/{initial_count}")

        # Фильтр 3: Max Drawdown
        filtered = filtered[
            filtered['max_drawdown'] <= self.FILTERS['max_drawdown']
        ].copy()
        print(f"  Max Drawdown <= {self.FILTERS['max_drawdown']*100}%: {len(filtered)}/{initial_count}")

        # Фильтр 4: Profit Factor
        filtered = filtered[
            filtered['profit_factor'] >= self.FILTERS['profit_factor']
        ].copy()
        print(f"  Profit Factor >= {self.FILTERS['profit_factor']}: {len(filtered)}/{initial_count}")

        # Фильтр 5: Consecutive Wins
        filtered = filtered[
            filtered['consecutive_wins'] >= self.FILTERS['consecutive_wins_min']
        ].copy()
        print(f"  Min {self.FILTERS['consecutive_wins_min']} побед подряд: {len(filtered)}/{initial_count}")

        # Фильтр 6: PnL per trade
        filtered = filtered[
            filtered['avg_pnl_per_trade'] >= self.FILTERS['pnl_per_trade_min']
        ].copy()
        print(f"  Avg PnL >= {self.FILTERS['pnl_per_trade_min']}₽: {len(filtered)}/{initial_count}")

        print(f"\n✅ Прошло фильтры: {len(filtered)}/{initial_count} ({len(filtered)/initial_count*100:.1f}%)")

        return filtered

    def calculate_score(self, row: pd.Series) -> float:
        """Расчет итогового скора (0-100)"""
        score = 0

        # 1. Win Rate (30% вес) - ГЛАВНЫЙ ПРЕДИКТОР
        score += min(row['win_rate'] * self.SCORING_WEIGHTS['win_rate'] * 100, 30)

        # 2. Profit Factor (20% вес)
        score += min(row['profit_factor'] * self.SCORING_WEIGHTS['profit_factor'] * 10, 20)

        # 3. Avg PnL (15% вес)
        score += min(row['avg_pnl_per_trade'] / 10 * self.SCORING_WEIGHTS['avg_pnl'] * 10, 15)

        # 4. Max Drawdown (15% вес) - чем меньше, тем лучше
        score += max((1 - row['max_drawdown']) * self.SCORING_WEIGHTS['max_drawdown'] * 100, 0)

        # 5. Consistency (10% вес)
        score += min(row['consecutive_wins'] * self.SCORING_WEIGHTS['consistency'] * 5, 10)

        # 6. Sharpe (10% вес)
        score += min(row.get('sharpe_ratio', 0) * self.SCORING_WEIGHTS['sharpe'] * 10, 10)

        return score

    def get_tier(self, score: float, metrics: Dict) -> str:
        """Классификация стратегии по tier"""
        if score >= 80 and metrics['win_rate'] >= 0.75:
            return 'S-TIER'
        elif score >= 70 and metrics['win_rate'] >= 0.70:
            return 'A-TIER'
        elif score >= 60 and metrics['win_rate'] >= 0.60:
            return 'B-TIER'
        elif score >= 50 and metrics['win_rate'] >= 0.50:
            return 'C-TIER'
        else:
            return 'D-TIER'

    def save_strategies_to_json(self, strategies: List[Dict]):
        """Сохранение стратегий в JSON"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = Path(f"/Users/svd/startTwo/strategies_{timestamp}.json")

        with open(output_path, 'w') as f:
            json.dump(strategies, f, indent=2)

        print(f"\n✅ Стратегии сохранены: {output_path}")

    def generate_summary_report(self, strategies: List[Dict]):
        """Генерация отчета"""
        print("\n" + "="*80)
        print("📊 ОТЧЕТ ПО СТРАТЕГИЯМ")
        print("="*80)

        by_category = {}
        for s in strategies:
            cat = s.get('category', 'OTHER')
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(s)

        print(f"\n📈 По категориям:")
        for cat, strs in by_category.items():
            print(f"  {cat}: {len(strs)} стратегий")

        print(f"\n🎯 Примеры стратегий:")
        for s in strategies[:10]:
            print(f"  - {s['name']} ({s['category']})")

if __name__ == "__main__":
    print("🚀 ГЕНЕРАТОР СТРАТЕГИЙ 2.0")
    print("="*80)
    print("📊 На основе анализа 35,000+ сделок")
    print("📈 100 тикеров MOEX")
    print("="*80)

    generator = StrategyGenerator()

    # Генерация всех стратегий
    all_strategies = generator.generate_all_strategies()

    # Сохранение
    generator.save_strategies_to_json(all_strategies)

    # Отчет
    generator.generate_summary_report(all_strategies)

    print("\n" + "="*80)
    print("✅ Готово! Запустите бэктестер для тестирования стратегий")
    print("="*80)
