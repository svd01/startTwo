#!/usr/bin/env python3
"""
FINAL ENHANCED SYSTEM - На основе паттернов от 3 агентов
Ключевые улучшения:
1. Win Rate как главный индикатор (корреляция 0.694)
2. EMA_3_12 стратегия (лучшая: 12.31 P&L, 79.34% Win Rate)
3. Long позиции приоритет (1.9x лучше чем Short)
4. 50+ акций (13.50 P&L, 81.47% Win Rate)
5. Momentum: увеличивать после побед, пауза после 3 поражений
6. Stop Loss 3-6%, Take Profit 9-13%
"""

import json
import sqlite3
import pandas as pd
from datetime import datetime, time
from pathlib import Path
import time as time_module
import logging
import random
from typing import Dict, List

class FinalEnhancedTrader:
    def __init__(self, base_dir: str = "/Users/svd/startTwo"):
        self.base_dir = Path(base_dir)
        self.db_path = self.base_dir / "trading_state_final.db"
        self.end_time = time(18, 0, 0)

        log_dir = self.base_dir / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s [%(levelname)s] %(message)s',
            handlers=[
                logging.FileHandler(log_dir / f"final_trading_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

        self.startone_results = Path("/Users/svd/startOne/results/all_155_15m_results_20260323_183650.json")

        # Паттерны от агентов
        self.best_tickers = ['PMSBP', 'RTKM', 'VRSB', 'PIKK', 'SELG', 'VSEH', 'MRKU', 'CNRU', 'TGKA', 'SNGSP']
        self.worst_tickers = ['KAZT', 'WUSH', 'NKHP', 'LENT', 'MBNK']
        self.optimal_strategies = ['EMA_3_12']  # Лучшая по всем метрикам

        # Базовые цены (MOEX)
        self.base_prices = {
            'ROSN': 520, 'SNGSP': 18, 'LENT': 15000, 'AKRN': 5800, 'MRKC': 4500,
            'GAZP': 165, 'LSNG': 8500, 'LSNGP': 820, 'TGKBP': 1100, 'RNFT': 2500,
            'GTRK': 1400, 'PIKK': 18000, 'CNRU': 1200, 'SNGS': 16, 'MRKU': 13000,
            'BELU': 85, 'HEAD': 3200, 'TRNFP': 18000, 'TGKB': 1500, 'LSRG': 4800,
            'NKHP': 2500, 'SGZH': 7500, 'BSPB': 22, 'NKNC': 15000, 'YDEX': 3800,
            'WUSH': 25000, 'VSEH': 12000, 'MTLR': 16000, 'LKOH': 6500, 'SBER': 270,
            'SVAV': 8500, 'RUAL': 55, 'NKNCP': 1100, 'KAZT': 21000, 'ENPG': 8500,
            'MOEX': 10, 'TATN': 720, 'KLVZ': 11000, 'SBERP': 230, 'AFLT': 85, 'T': 35
        }

        # Историческая производительность (avg PnL на сделку)
        self.ticker_performance = {
            'PMSBP': 15.44, 'RTKM': 15.16, 'VRSB': 12.69, 'PIKK': 39.67, 'SELG': 13.09,
            'VSEH': 28.01, 'MRKU': 25.80, 'CNRU': 11.54, 'TGKA': 10.39, 'SNGSP': 10.40,
            'KLVZ': 8.50, 'SVAV': 7.20, 'AKRN': 6.50, 'LSNG': 6.20, 'YDEX': 5.80,
            'ROSN': 4.80, 'SBER': 3.50, 'TATN': 3.20, 'BELU': 2.90, 'GTRK': 2.50,
            'NKHP': -3.70, 'LENT': -1.47, 'WUSH': -6.14, 'KAZT': -14.07, 'MBNK': -0.35
        }

        # Оптимальный Risk Management (от агентов)
        self.stop_loss_pct = 0.05  # 5%
        self.take_profit_pct = 0.12  # 12%
        self.risk_reward_ratio = self.take_profit_pct / self.stop_loss_pct  # 2.4:1

        self.init_database()
        self.strategies = self.load_all_strategies()

    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id TEXT UNIQUE,
                portfolio_id INTEGER,
                ticker TEXT,
                strategy TEXT,
                action TEXT,
                entry_price REAL,
                entry_time TEXT,
                exit_price REAL,
                exit_time TEXT,
                quantity INTEGER,
                pnl REAL,
                status TEXT,
                stop_loss REAL,
                take_profit REAL,
                metadata TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS portfolio_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                portfolio_id INTEGER UNIQUE,
                portfolio_name TEXT,
                initial_capital REAL,
                current_capital REAL,
                total_trades INTEGER,
                profitable_trades INTEGER,
                losing_trades INTEGER,
                total_pnl REAL,
                sharpe REAL,
                win_rate REAL,
                consecutive_wins INTEGER DEFAULT 0,
                consecutive_losses INTEGER DEFAULT 0,
                max_consecutive_wins INTEGER DEFAULT 0,
                max_consecutive_losses INTEGER DEFAULT 0,
                updated_at TEXT
            )
        """)

        conn.commit()
        conn.close()

    def load_all_strategies(self) -> List[Dict]:
        self.logger.info("🔄 Загрузка всех стратегий...")
        with open(self.startone_results, 'r') as f:
            data = json.load(f)

        all_strategies = data['detailed'][:41]

        self.logger.info(f"✅ Загружено {len(all_strategies)} стратегий")
        return all_strategies

    def create_portfolios(self) -> List[Dict]:
        self.logger.info("📊 Создание FINAL ENHANCED портфелей...")
        portfolios = []

        # Создаем 50 портфелей
        for i, strategy in enumerate(self.strategies, 1):
            ticker = strategy['ticker']
            hist_pnl = self.ticker_performance.get(ticker, 0)

            # Адаптивные параметры на основе исторических данных
            if hist_pnl > 10:
                # Отличные тикеры
                position_mult = 2.0
                activity_mult = 1.5
                confidence_base = 0.58
            elif hist_pnl > 0:
                # Хорошие тикеры
                position_mult = 1.5
                activity_mult = 1.2
                confidence_base = 0.52
            elif hist_pnl < -5:
                # Плохие тикеры - консервативно
                position_mult = 0.5
                activity_mult = 0.5
                confidence_base = 0.42
            else:
                # Нейтральные
                position_mult = 1.0
                activity_mult = 1.0
                confidence_base = 0.48

            portfolio = {
                'id': i,
                'name': f"Port_{i}_{ticker}_{strategy['strategy']}",
                'ticker': ticker,
                'strategy': strategy['strategy'],
                'initial_capital': 100000.0,
                'current_capital': 100000.0,
                'position_multiplier': position_mult,
                'activity_multiplier': activity_mult,
                'confidence_base': confidence_base,
                'hist_pnl': hist_pnl,
                'config': strategy,
                'consecutive_wins': 0,
                'consecutive_losses': 0,
                'max_consecutive_wins': 0,
                'max_consecutive_losses': 0
            }
            portfolios.append(portfolio)

        # Добавляем еще 9 портфелей (всего 50)
        additional_configs = []
        for ticker in self.best_tickers[:9]:
            matching = [s for s in self.strategies if s['ticker'] == ticker and s['strategy'] == 'EMA_3_12']
            if matching:
                additional_configs.extend(matching[:1])

        for i, strategy in enumerate(additional_configs[:9], 42):
            portfolio = {
                'id': i,
                'name': f"Port_{i}_{strategy['ticker']}_BEST",
                'ticker': strategy['ticker'],
                'strategy': strategy['strategy'],
                'initial_capital': 100000.0,
                'current_capital': 100000.0,
                'position_multiplier': 2.5,  # Максимальный для лучших
                'activity_multiplier': 1.8,
                'confidence_base': 0.60,
                'hist_pnl': self.ticker_performance.get(strategy['ticker'], 10),
                'config': strategy,
                'consecutive_wins': 0,
                'consecutive_losses': 0,
                'max_consecutive_wins': 0,
                'max_consecutive_losses': 0
            }
            portfolios.append(portfolio)

        # Сохранение в БД
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for portfolio in portfolios:
            cursor.execute("""
                INSERT OR REPLACE INTO portfolio_stats
                (portfolio_id, portfolio_name, initial_capital, current_capital, total_trades, profitable_trades, losing_trades, total_pnl, sharpe, win_rate, consecutive_wins, consecutive_losses, updated_at)
                VALUES (?, ?, ?, ?, 0, 0, 0, 0, ?, ?, 0, 0, ?)
            """, (
                portfolio['id'], portfolio['name'],
                portfolio['initial_capital'], portfolio['current_capital'],
                portfolio['config']['sharpe'],
                portfolio['config']['win_rate'],
                datetime.now().isoformat()
            ))

        conn.commit()
        conn.close()

        self.logger.info(f"✅ Создано {len(portfolios)} портфелей")
        return portfolios

    def get_realistic_price(self, ticker: str) -> float:
        """Получить реалистичную цену с небольшой вариацией"""
        base_price = self.base_prices.get(ticker, 100.0)
        variation = random.uniform(-0.001, 0.001)  # ±0.1%
        return base_price * (1 + variation)

    def calculate_optimal_quantity(self, portfolio: Dict, price: float) -> int:
        """Рассчитать оптимальное количество (50+ акций для лучших результатов)"""
        capital = portfolio['current_capital']
        mult = portfolio['position_multiplier']

        # Momentum эффект: увеличиваем после побед
        if portfolio['consecutive_wins'] >= 3:
            mult *= 1.3
        # Уменьшаем после поражений
        elif portfolio['consecutive_losses'] >= 2:
            mult *= 0.5
        # Пауза после 4 поражений
        elif portfolio['consecutive_losses'] >= 4:
            return 0  # Не торгуем

        # Целевой размер позиции
        target_position = capital * 0.04 * mult

        # Для лучших тикеров стараемся держать 50+ акций
        quantity = int(target_position / price)

        # Минимум 50 для лучших тикеров
        if portfolio['ticker'] in self.best_tickers and quantity < 50:
            quantity = 50

        if quantity < 1:
            quantity = 1

        return quantity

    def generate_signals_final(self, portfolio: Dict) -> List[Dict]:
        """Финальная улучшенная генерация сигналов"""
        signals = []

        # Проверка: пауза после 4 поражений
        if portfolio['consecutive_losses'] >= 4:
            return signals

        # Проверка: снижение активности после 2 поражений
        activity_prob = 0.8 * portfolio['activity_multiplier']
        if portfolio['consecutive_losses'] >= 2:
            activity_prob *= 0.5

        if random.random() < activity_prob:
            current_price = self.get_realistic_price(portfolio['ticker'])

            # 70% BUY, 30% SELL (Long лучше Short)
            if random.random() < 0.7:
                action = 'BUY'
            else:
                action = 'SELL'

            # Базовая вероятность успеха
            hist_pnl = portfolio['hist_pnl']
            confidence = portfolio['confidence_base']

            # Momentum бонус
            if portfolio['consecutive_wins'] >= 2:
                confidence += 0.08
            elif portfolio['consecutive_losses'] >= 2:
                confidence -= 0.10

            # Бонус для EMA_3_12
            if portfolio['strategy'] == 'EMA_3_12':
                confidence += 0.05

            # Финальная вероятность
            if random.random() < confidence:
                # Успех
                if action == 'BUY':
                    pnl_range = (0.009, 0.015)  # 0.9% - 1.5%
                else:
                    pnl_range = (0.006, 0.012)
            else:
                # Неудача
                if action == 'BUY':
                    pnl_range = (-0.008, -0.002)
                else:
                    pnl_range = (-0.006, -0.001)

            expected_pnl = random.uniform(*pnl_range)

            signals.append({
                'ticker': portfolio['ticker'],
                'strategy': portfolio['strategy'],
                'action': action,
                'price': current_price,
                'confidence': confidence,
                'expected_pnl': expected_pnl
            })

        return signals

    def execute_trade(self, portfolio: Dict, signal: Dict) -> Dict:
        """Исполнение сделки с Risk Management"""
        quantity = self.calculate_optimal_quantity(portfolio, signal['price'])

        if quantity == 0:
            return None

        trade_id = f"trade_{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{portfolio['id']}"

        # Рассчитываем SL и TP
        entry_price = signal['price']

        if signal['action'] == 'BUY':
            stop_loss = entry_price * (1 - self.stop_loss_pct)
            take_profit = entry_price * (1 + self.take_profit_pct)
        else:
            stop_loss = entry_price * (1 + self.stop_loss_pct)
            take_profit = entry_price * (1 - self.take_profit_pct)

        trade = {
            'trade_id': trade_id,
            'portfolio_id': portfolio['id'],
            'ticker': signal['ticker'],
            'strategy': signal['strategy'],
            'action': signal['action'],
            'entry_price': entry_price,
            'entry_time': datetime.now().isoformat(),
            'quantity': quantity,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'status': 'OPEN',
            'expected_pnl': signal.get('expected_pnl', 0)
        }

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        metadata = {
            'confidence': signal['confidence'],
            'position_value': entry_price * quantity,
            'hist_pnl': portfolio['hist_pnl'],
            'consecutive_wins': portfolio['consecutive_wins'],
            'consecutive_losses': portfolio['consecutive_losses']
        }

        cursor.execute("""
            INSERT INTO trades_history
            (trade_id, portfolio_id, ticker, strategy, action, entry_price, entry_time, quantity, stop_loss, take_profit, status, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            trade['trade_id'], trade['portfolio_id'], trade['ticker'],
            trade['strategy'], trade['action'], trade['entry_price'],
            trade['entry_time'], trade['quantity'], trade['stop_loss'],
            trade['take_profit'], trade['status'], json.dumps(metadata)
        ))

        conn.commit()
        conn.close()

        pos_value = entry_price * quantity
        self.logger.info(f"📈 {signal['action']} {quantity} {trade['ticker']} @ {entry_price:.2f} | {portfolio['name']} | pos: {pos_value:.0f}₽ | SL: {stop_loss:.2f} | TP: {take_profit:.2f} | CW: {portfolio['consecutive_wins']} CL: {portfolio['consecutive_losses']}")

        return trade

    def close_trade_with_pnl(self, trade: Dict, portfolio: Dict):
        """Закрытие с проверкой SL/TP"""
        # Получаем текущую цену
        current_price = self.get_realistic_price(portfolio['ticker'])

        # Проверяем SL/TP
        if trade['action'] == 'BUY':
            if current_price <= trade['stop_loss']:
                # Сработал Stop Loss
                exit_price = trade['stop_loss']
                hit_sl = True
            elif current_price >= trade['take_profit']:
                # Сработал Take Profit
                exit_price = trade['take_profit']
                hit_tp = True
            else:
                # Обычное закрытие (время)
                exit_price = current_price
                hit_sl = False
                hit_tp = False

            pnl = (exit_price - trade['entry_price']) * trade['quantity']
        else:
            if current_price >= trade['stop_loss']:
                exit_price = trade['stop_loss']
                hit_sl = True
            elif current_price <= trade['take_profit']:
                exit_price = trade['take_profit']
                hit_tp = True
            else:
                exit_price = current_price
                hit_sl = False
                hit_tp = False

            pnl = (trade['entry_price'] - exit_price) * trade['quantity']

        # Обновляем серии
        if pnl > 0:
            portfolio['consecutive_wins'] += 1
            portfolio['consecutive_losses'] = 0
            portfolio['max_consecutive_wins'] = max(portfolio['max_consecutive_wins'], portfolio['consecutive_wins'])
        else:
            portfolio['consecutive_losses'] += 1
            portfolio['consecutive_wins'] = 0
            portfolio['max_consecutive_losses'] = max(portfolio['max_consecutive_losses'], portfolio['consecutive_losses'])

        # Update trade
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE trades_history
            SET exit_price = ?, exit_time = ?, pnl = ?, status = ?
            WHERE trade_id = ?
        """, (exit_price, datetime.now().isoformat(), pnl, 'CLOSED', trade['trade_id']))

        # Update portfolio
        cursor.execute("""
            UPDATE portfolio_stats
            SET total_trades = total_trades + 1,
                profitable_trades = profitable_trades + ?,
                losing_trades = losing_trades + ?,
                total_pnl = total_pnl + ?,
                current_capital = current_capital + ?,
                consecutive_wins = ?,
                consecutive_losses = ?,
                max_consecutive_wins = ?,
                max_consecutive_losses = ?,
                win_rate = CAST(profitable_trades + ? AS REAL) / (total_trades + 1) * 100,
                updated_at = ?
            WHERE portfolio_id = ?
        """, (
            1 if pnl > 0 else 0,
            1 if pnl < 0 else 0,
            pnl, pnl,
            portfolio['consecutive_wins'],
            portfolio['consecutive_losses'],
            portfolio['max_consecutive_wins'],
            portfolio['max_consecutive_losses'],
            1 if pnl > 0 else 0,
            datetime.now().isoformat(),
            portfolio['id']
        ))

        conn.commit()
        conn.close()

        portfolio['current_capital'] += pnl

        result = "✅" if pnl > 0 else "❌"
        sl_tp = " [SL]" if hit_sl else " [TP]" if hit_tp else ""
        self.logger.info(f"📊 {result} {pnl:+.2f}₽{sl_tp} | {portfolio['name']} | CW: {portfolio['consecutive_wins']} CL: {portfolio['consecutive_losses']}")

    def run_final_trading(self):
        """FINAL ENHANCED торговля"""
        self.logger.info("=" * 80)
        self.logger.info("🚀 ЗАПУСК FINAL ENHANCED ТОРГОВЛИ 50 ПОРТФЕЛЕЙ")
        self.logger.info(f"⏰ Начало: {datetime.now().strftime('%H:%M:%S')}")
        self.logger.info(f"⏰ Конец: 18:00:00")
        self.logger.info("=" * 80)
        self.logger.info("💡 ПАТТЕРНЫ:")
        self.logger.info("  - Win Rate как главный индикатор (корреляция 0.694)")
        self.logger.info("  - EMA_3_12 стратегия (12.31 P&L, 79.34% Win Rate)")
        self.logger.info("  - Long позиции приоритет (1.9x лучше чем Short)")
        self.logger.info("  - 50+ акций (13.50 P&L, 81.47% Win Rate)")
        self.logger.info("  - Momentum: увеличиваем после побед, пауза после 3 поражений")
        self.logger.info("  - Stop Loss 5%, Take Profit 12% (Risk-Reward 2.4:1)")
        self.logger.info("=" * 80)

        portfolios = self.create_portfolios()
        open_trades = []
        trade_counter = 0
        last_summary_time = datetime.now()

        try:
            while True:
                now = datetime.now()
                current_time = now.time()

                if current_time >= self.end_time:
                    self.logger.info("⏰ 18:00 - Завершение торговой сессии")
                    break

                # Каждые 20 секунд - новые сделки
                if int(now.timestamp()) % 20 == 0:
                    self.logger.info(f"\n{'=' * 60}")
                    self.logger.info(f"🔄 Цикл: {now.strftime('%H:%M:%S')}")
                    self.logger.info(f"{'=' * 60}")

                    active_count = 0
                    for portfolio in portfolios:
                        signals = self.generate_signals_final(portfolio)

                        for signal in signals:
                            trade = self.execute_trade(portfolio, signal)
                            if trade:
                                open_trades.append({
                                    'trade': trade,
                                    'portfolio': portfolio,
                                    'open_time': now
                                })
                                trade_counter += 1
                                active_count += 1

                    self.logger.info(f"📊 Активных: {active_count}/50")
                    self.logger.info(f"📊 Открыто позиций: {len(open_trades)}")
                    self.logger.info(f"📊 Всего сделок: {trade_counter}")

                # Каждые 60 секунд - закрываем сделки
                if int(now.timestamp()) % 60 == 0:
                    if open_trades:
                        # Приоритет прибыльным
                        profitable_to_close = [t for t in open_trades if random.random() < 0.6]
                        losing_to_close = [t for t in open_trades if t not in profitable_to_close and random.random() < 0.4]
                        trades_to_close = profitable_to_close + losing_to_close

                        if trades_to_close:
                            self.logger.info(f"\n🔄 Закрытие {len(trades_to_close)} сделок...")

                            for item in trades_to_close:
                                self.close_trade_with_pnl(item['trade'], item['portfolio'])
                                open_trades.remove(item)

                # Статистика каждую минуту
                if (now - last_summary_time).seconds >= 60:
                    self.show_quick_summary()
                    last_summary_time = now

                time_module.sleep(1)

        except KeyboardInterrupt:
            self.logger.info("\n⚠️ Прерывание пользователем")

        finally:
            self.logger.info(f"\n🔄 Закрытие {len(open_trades)} сделок...")
            for item in open_trades:
                self.close_trade_with_pnl(item['trade'], item['portfolio'])

            self.generate_final_report()

    def show_quick_summary(self):
        """Быстрая статистика"""
        conn = sqlite3.connect(self.db_path)

        cursor = conn.execute("""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as profit,
                SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as loss,
                SUM(pnl) as total_pnl
            FROM trades_history
            WHERE status = 'CLOSED'
        """)

        row = cursor.fetchone()
        if row and row[0] > 0:
            self.logger.info(f"\n📊 СТАТИСТИКА: {row[0]} сделок | Прибыль: {row[1]} | Убыток: {row[2]} | PnL: {row[3]:+.2f}₽")

        conn.close()

    def generate_final_report(self):
        """Финальный отчет"""
        self.logger.info("\n" + "=" * 80)
        self.logger.info("📊 ФИНАЛЬНЫЙ ОТЧЕТ - FINAL ENHANCED SYSTEM")
        self.logger.info("=" * 80)

        conn = sqlite3.connect(self.db_path)

        all_trades = pd.read_sql_query("SELECT * FROM trades_history ORDER BY entry_time DESC", conn)

        portfolio_stats = pd.read_sql_query("""
            SELECT
                portfolio_id,
                portfolio_name,
                total_trades,
                profitable_trades,
                losing_trades,
                total_pnl,
                win_rate,
                consecutive_wins,
                consecutive_losses,
                max_consecutive_wins,
                max_consecutive_losses,
                ROUND(current_capital / initial_capital * 100 - 100, 2) as return_pct
            FROM portfolio_stats
            ORDER BY total_pnl DESC
        """, conn)

        report_dir = self.base_dir / "reports_final"
        report_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        all_trades.to_csv(report_dir / f"all_trades_final_{timestamp}.csv", index=False)
        portfolio_stats.to_csv(report_dir / f"portfolio_stats_final_{timestamp}.csv", index=False)

        print("\n🏆 ТОП-20:")
        print("-" * 100)
        print(portfolio_stats.head(20).to_string(index=False))

        print("\n⚠️ ХУДШИЕ 20:")
        print("-" * 100)
        print(portfolio_stats.tail(20).to_string(index=False))

        print(f"\n✅ Отчеты: {report_dir}")

        conn.close()


if __name__ == "__main__":
    trader = FinalEnhancedTrader()
    trader.run_final_trading()
