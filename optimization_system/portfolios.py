#!/usr/bin/env python3
"""
Portfolio Creator - 300+ портфелей с максимальным покрытием
=============================================================
Новые требования:
- 30 лучших на тикер (15 long + 15 short)
- 5 на regime (bull/bear/ranging для long и short)
- Максимум разных стратегий
- 300+ портфелей
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path
from typing import Dict, List, Any, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class PortfolioCreator:
    """Создание 300+ портфелей с максимальным покрытием"""

    def __init__(self, config: Dict):
        self.config = config
        self.portfolios_config = config.get('portfolios', {})
        self.filters_config = config.get('filters', {})

    def create_portfolios(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Создать 300+ портфелей

        Args:
            df: multi-index DataFrame с результатами

        Returns:
            словарь портфелей
        """
        logger.info("Creating 300+ portfolios...")

        portfolios = {}

        # 1. Portfolios by ticker (120) - 30 лучших на тикер
        logger.info("Creating by_ticker portfolios (120)...")
        by_ticker = self._create_by_ticker(df, n=120)
        portfolios.update(by_ticker)

        # 2. Portfolios by strategy (120) - по типам стратегий
        logger.info("Creating by_strategy portfolios (120)...")
        by_strategy = self._create_by_strategy(df, n=120)
        portfolios.update(by_strategy)

        # 3. Portfolios by regime (30) - bull/bear/ranging
        logger.info("Creating by_regime portfolios (30)...")
        by_regime = self._create_by_regime(df, n=30)
        portfolios.update(by_regime)

        # 4. Portfolios by TP/SL (30) - консервативные/агрессивные
        logger.info("Creating by_tp_sl portfolios (30)...")
        by_tp_sl = self._create_by_tp_sl(df, n=30)
        portfolios.update(by_tp_sl)

        logger.info(f"✅ Created {len(portfolios)} portfolios")

        return portfolios

    def _get_top_per_ticker(self, df: pd.DataFrame, ticker: str, n: int = 30) -> pd.DataFrame:
        """
        Получить ТОП-30 для тикера (15 long + 15 short)

        Args:
            df: DataFrame с результатами
            ticker: тикер
            n: количество (по умолчанию 30)

        Returns:
            DataFrame с топ стратегиями
        """
        try:
            ticker_df = df.loc[ticker]

            # Разделяем на long и short
            long_strategies = ticker_df[ticker_df.index.get_level_values('strategy').str.contains('long')]
            short_strategies = ticker_df[ticker_df.index.get_level_values('strategy').str.contains('short')]

            # Берем ТОП-15 из каждого направления
            top_long = long_strategies.nlargest(15, 'score') if len(long_strategies) > 0 else pd.DataFrame()
            top_short = short_strategies.nlargest(15, 'score') if len(short_strategies) > 0 else pd.DataFrame()

            # Объединяем
            top_all = pd.concat([top_long, top_short])

            # Сортируем по score
            top_all = top_all.sort_values('score', ascending=False)

            return top_all.head(n)

        except KeyError:
            return pd.DataFrame()

    def _get_top_per_regime(self, df: pd.DataFrame, ticker: str, regime: str, direction: str, n: int = 5) -> pd.DataFrame:
        """
        Получить ТОП-5 для тикера+regime+direction

        Args:
            df: DataFrame с результатами
            ticker: тикер
            regime: bull/bear/ranging
            direction: long/short
            n: количество

        Returns:
            DataFrame с топ стратегиями
        """
        try:
            ticker_df = df.loc[ticker]

            # Фильтруем по regime и direction
            filtered = ticker_df[
                (ticker_df.index.get_level_values('regime') == regime) &
                (ticker_df.index.get_level_values('strategy').str.contains(direction))
            ]

            # Берем ТОП-N
            top_n = filtered.nlargest(n, 'score')

            return top_n

        except (KeyError, ValueError):
            return pd.DataFrame()

    def _ensure_diversity(self, strategies: List[Dict], max_per_ticker: int = 8) -> List[Dict]:
        """
        Обеспечить диверсификацию - не больше max_per_ticker стратегий на один тикер

        Args:
            strategies: список стратегий
            max_per_ticker: максимум на тикер

        Returns:
            отфильтрованный список
        """
        # Считаем стратегии на тикер
        ticker_counts = {}
        for s in strategies:
            ticker = s['ticker']
            ticker_counts[ticker] = ticker_counts.get(ticker, 0) + 1

        # Если все в норме - возвращаем как есть
        if all(count <= max_per_ticker for count in ticker_counts.values()):
            return strategies

        # Иначе удаляем лишние (с наименьшим score)
        filtered = []
        ticker_used = {}

        for s in sorted(strategies, key=lambda x: x['score'], reverse=True):
            ticker = s['ticker']
            used = ticker_used.get(ticker, 0)

            if used < max_per_ticker:
                filtered.append(s)
                ticker_used[ticker] = used + 1

        return filtered

    def _create_by_ticker(self, df: pd.DataFrame, n: int = 120) -> Dict[str, Any]:
        """Создать 120 портфелей по тикерам"""
        portfolios = {}
        tickers = sorted(df.index.get_level_values('ticker').unique())

        # Разбиваем тикеры на группы по 4-5
        tickers_per_portfolio = 4
        n_groups = (len(tickers) + tickers_per_portfolio - 1) // tickers_per_portfolio

        portfolio_id = 0
        for group_idx in range(n_groups):
            if portfolio_id >= n:
                break

            # Берем группу тикеров
            start_idx = group_idx * tickers_per_portfolio
            end_idx = min(start_idx + tickers_per_portfolio, len(tickers))
            group_tickers = tickers[start_idx:end_idx]

            # Создаем несколько портфелей для этой группы с разным составом
            for variation in range(3):  # 3 вариации на группу
                if portfolio_id >= n:
                    break

                strategies = []

                # Для каждого тикера берем ТОП-30
                for ticker in group_tickers:
                    top_for_ticker = self._get_top_per_ticker(df, ticker, n=30)

                    for idx, row in top_for_ticker.iterrows():
                        strategy_name = idx[1]
                        regime = idx[2]
                        direction = 'long' if 'long' in strategy_name else 'short'

                        strategies.append({
                            'ticker': ticker,
                            'strategy': strategy_name,
                            'regime': regime,
                            'direction': direction,
                            'config': self._extract_config(row, strategy_name),
                            'score': row['score'],
                            'sharpe': row['sharpe'],
                            'return': row['return'],
                            'win_rate': row['win_rate']
                        })

                # Обеспечиваем диверсификацию
                strategies = self._ensure_diversity(strategies, max_per_ticker=8)

                # Перемешиваем для вариаций
                if variation == 1:
                    strategies = strategies[::2]  # Каждая вторая
                elif variation == 2:
                    strategies = strategies[1::2]  # Каждая вторая со смещением

                if len(strategies) > 0:
                    pf_id = f'pf_ticker_{portfolio_id+1:03d}'
                    portfolios[pf_id] = {
                        'name': f'By Ticker {portfolio_id+1} (Group {group_idx+1}, Var {variation+1})',
                        'type': 'by_ticker',
                        'group': group_idx + 1,
                        'variation': variation + 1,
                        'strategies': strategies,
                        'capital': 100000,
                        'created_at': datetime.now().isoformat()
                    }
                    portfolio_id += 1

        return portfolios

    def _create_by_strategy(self, df: pd.DataFrame, n: int = 120) -> Dict[str, Any]:
        """Создать 120 портфелей по типам стратегий"""
        portfolios = {}

        # Типы стратегий
        strategy_types = [
            'ema_long', 'sma_long', 'sma_ema_long', 'rsi_long', 'macd_long',
            'ema_short', 'sma_short', 'sma_ema_short', 'rsi_short', 'macd_short', 'bbands_short'
        ]

        portfolio_id = 0
        portfolios_per_type = n // len(strategy_types)

        for strategy_type in strategy_types:
            if portfolio_id >= n:
                break

            # Фильтруем по типу стратегии
            type_strategies = df[df.index.get_level_values('strategy') == strategy_type]

            if len(type_strategies) == 0:
                continue

            # Создаем несколько портфелей для этого типа
            for i in range(portfolios_per_type):
                if portfolio_id >= n:
                    break

                # Берем ТОП-25 для этого типа
                top_strategies = type_strategies.nlargest(25, 'score')

                strategies = []
                for idx, row in top_strategies.iterrows():
                    ticker = idx[0]
                    regime = idx[2]
                    direction = 'long' if 'long' in strategy_type else 'short'

                    strategies.append({
                        'ticker': ticker,
                        'strategy': strategy_type,
                        'regime': regime,
                        'direction': direction,
                        'config': self._extract_config(row, strategy_type),
                        'score': row['score'],
                        'sharpe': row['sharpe'],
                        'return': row['return'],
                        'win_rate': row['win_rate']
                    })

                # Диверсификация по тикерам
                strategies = self._ensure_diversity(strategies, max_per_ticker=6)

                if len(strategies) > 0:
                    pf_id = f'pf_strategy_{portfolio_id+1:03d}'
                    portfolios[pf_id] = {
                        'name': f'By Strategy {strategy_type} #{i+1}',
                        'type': 'by_strategy',
                        'strategy_type': strategy_type,
                        'variation': i + 1,
                        'strategies': strategies,
                        'capital': 100000,
                        'created_at': datetime.now().isoformat()
                    }
                    portfolio_id += 1

        return portfolios

    def _create_by_regime(self, df: pd.DataFrame, n: int = 30) -> Dict[str, Any]:
        """Создать 30 портфелей по regime (10 на regime)"""
        portfolios = {}
        regimes = ['bull', 'bear', 'ranging']
        portfolio_id = 0

        for regime in regimes:
            # 10 портфелей на regime
            for i in range(10):
                if portfolio_id >= n:
                    break

                strategies = []

                # Собираем стратегии для этого regime (и long, и short)
                regime_strategies = df[df.index.get_level_values('regime') == regime]

                # Берем ТОП-30 для этого regime
                top_strategies = regime_strategies.nlargest(30, 'score')

                for idx, row in top_strategies.iterrows():
                    ticker = idx[0]
                    strategy_name = idx[1]
                    direction = 'long' if 'long' in strategy_name else 'short'

                    strategies.append({
                        'ticker': ticker,
                        'strategy': strategy_name,
                        'regime': regime,
                        'direction': direction,
                        'config': self._extract_config(row, strategy_name),
                        'score': row['score'],
                        'sharpe': row['sharpe'],
                        'return': row['return'],
                        'win_rate': row['win_rate']
                    })

                # Диверсификация
                strategies = self._ensure_diversity(strategies, max_per_ticker=7)

                if len(strategies) > 0:
                    pf_id = f'pf_regime_{portfolio_id+1:03d}'
                    portfolios[pf_id] = {
                        'name': f'By Regime {regime.upper()} #{i+1}',
                        'type': 'by_regime',
                        'regime': regime,
                        'variation': i + 1,
                        'strategies': strategies,
                        'capital': 100000,
                        'created_at': datetime.now().isoformat()
                    }
                    portfolio_id += 1

        return portfolios

    def _create_by_tp_sl(self, df: pd.DataFrame, n: int = 30) -> Dict[str, Any]:
        """Создать 30 портфелей по TP/SL диапазонам"""
        portfolios = {}

        # TP/SL диапазоны
        tp_sl_ranges = [
            ([0.015, 0.025], 'ultra_conservative'),
            ([0.025, 0.035], 'conservative'),
            ([0.035, 0.045], 'moderate'),
            ([0.045, 0.055], 'balanced'),
            ([0.055, 0.065], 'aggressive'),
            ([0.065, 0.08], 'very_aggressive'),
        ]

        portfolio_id = 0
        portfolios_per_range = n // len(tp_sl_ranges)

        for (tp_min, tp_max), range_name in tp_sl_ranges:
            if portfolio_id >= n:
                break

            # Фильтруем по TP диапазону
            # Извлекаем TP из config
            range_strategies = []

            for idx, row in df.iterrows():
                try:
                    tp = self._get_tp_from_row(row, idx[1])
                    if tp_min <= tp <= tp_max:
                        range_strategies.append((idx, row))
                except:
                    continue

            if len(range_strategies) == 0:
                continue

            # Создаем портфели для этого диапазона
            for i in range(portfolios_per_range):
                if portfolio_id >= n:
                    break

                # Сортируем по score и берем ТОП
                range_strategies_sorted = sorted(range_strategies, key=lambda x: x[1]['score'], reverse=True)
                top_strategies = range_strategies_sorted[:30]

                strategies = []
                for idx, row in top_strategies:
                    ticker = idx[0]
                    strategy_name = idx[1]
                    regime = idx[2]
                    direction = 'long' if 'long' in strategy_name else 'short'

                    strategies.append({
                        'ticker': ticker,
                        'strategy': strategy_name,
                        'regime': regime,
                        'direction': direction,
                        'config': self._extract_config(row, strategy_name),
                        'score': row['score'],
                        'sharpe': row['sharpe'],
                        'return': row['return'],
                        'win_rate': row['win_rate']
                    })

                # Диверсификация
                strategies = self._ensure_diversity(strategies, max_per_ticker=7)

                if len(strategies) > 0:
                    pf_id = f'pf_tp_sl_{portfolio_id+1:03d}'
                    portfolios[pf_id] = {
                        'name': f'By TP/SL {range_name.upper()} #{i+1}',
                        'type': 'by_tp_sl',
                        'range': range_name,
                        'variation': i + 1,
                        'strategies': strategies,
                        'capital': 100000,
                        'created_at': datetime.now().isoformat()
                    }
                    portfolio_id += 1

        return portfolios

    def _extract_config(self, row: pd.Series, strategy_name: str) -> Dict:
        """Извлечь config из row"""
        # В row уже должен быть config
        if 'config' in row and isinstance(row['config'], dict):
            return row['config']

        # Иначе извлекаем из индекса или параметров
        config = {}
        param_cols = ['fast', 'slow', 'tp', 'ts', 'sma_fast', 'sma_slow',
                     'ema_fast', 'ema_slow', 'rsi_period', 'oversold',
                     'macd_fast', 'macd_slow', 'macd_signal', 'period', 'std_dev']

        for col in param_cols:
            if col in row:
                config[col] = row[col]

        return config

    def _get_tp_from_row(self, row: pd.Series, strategy_name: str) -> float:
        """Извлечь TP из row"""
        # Пытаемся получить из config
        if 'config' in row and isinstance(row['config'], dict):
            return row['config'].get('tp', 0.04)

        # Иначе из колонки
        if 'tp' in row:
            return row['tp']

        return 0.04  # default

    def save_portfolios(self, portfolios: Dict[str, Any]):
        """Сохранить портфели в файл"""
        output_dir = Path('results/portfolios')
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / 'portfolios.json'

        with open(output_file, 'w') as f:
            json.dump(portfolios, f, indent=2, default=str)

        logger.info(f"✅ Portfolios saved to {output_file}")
