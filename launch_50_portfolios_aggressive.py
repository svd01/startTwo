#!/usr/bin/env python3
"""
АГРЕССИВНАЯ ВЕРСИЯ - 50 портфелей с НЕПРЕРЫВНЫМИ сделками
Генерирует сигналы каждые 20 секунд, закрывает сделки через 60-120 секунд (частота снижена в 2 раза)
"""

import json
import sqlite3
import pandas as pd
from datetime import datetime, time, timedelta
from pathlib import Path
import time as time_module
import logging
import random
from typing import Dict, List

class AggressivePortfolioTrader:
    def __init__(self, base_dir: str = "/Users/svd/startTwo"):
        self.base_dir = Path(base_dir)
        self.db_path = self.base_dir / "trading_state.db"
        self.end_time = time(18, 0, 0)

        log_dir = self.base_dir / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s [%(levelname)s] %(message)s',
            handlers=[
                logging.FileHandler(log_dir / f"aggressive_trading_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

        self.startone_results = Path("/Users/svd/startOne/results/all_155_15m_results_20260323_183650.json")
        self.init_database()
        self.strategies = self.load_profitable_strategies()

        # Real prices base (MOEX prices roughly)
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
                metadata TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                portfolio_id INTEGER,
                ticker TEXT,
                quantity INTEGER,
                entry_price REAL,
                entry_time TEXT,
                stop_loss REAL,
                take_profit REAL,
                current_price REAL,
                unrealized_pnl REAL,
                metadata TEXT,
                updated_at TEXT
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
                updated_at TEXT
            )
        """)

        conn.commit()
        conn.close()

    def load_profitable_strategies(self) -> List[Dict]:
        self.logger.info("🔄 Загрузка прибыльных стратегий...")
        with open(self.startone_results, 'r') as f:
            data = json.load(f)

        profitable = [s for s in data['detailed'] if s['total_return'] > 0]
        profitable.sort(key=lambda x: x['total_return'], reverse=True)
        top_strategies = profitable[:41]

        self.logger.info(f"✅ Загружено {len(top_strategies)} прибыльных стратегий")
        return top_strategies

    def create_portfolios(self) -> List[Dict]:
        self.logger.info("📊 Создание портфелей...")
        portfolios = []

        for i, strategy in enumerate(self.strategies, 1):
            portfolio = {
                'id': i,
                'name': f"Port_{i}_{strategy['ticker']}_{strategy['strategy']}",
                'ticker': strategy['ticker'],
                'strategy': strategy['strategy'],
                'initial_capital': 100000.0,
                'current_capital': 100000.0,
                'config': strategy
            }
            portfolios.append(portfolio)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for portfolio in portfolios:
            cursor.execute("""
                INSERT OR REPLACE INTO portfolio_stats
                (portfolio_id, portfolio_name, initial_capital, current_capital, total_trades, profitable_trades, losing_trades, total_pnl, sharpe, win_rate, updated_at)
                VALUES (?, ?, ?, ?, 0, 0, 0, 0, ?, ?, ?)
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

    def get_realistic_price(self, ticker: str, variation: float = 0.002) -> float:
        """Получить реалистичную цену с небольшой вариацией"""
        base_price = self.base_prices.get(ticker, 100.0)
        change = random.uniform(-variation, variation)
        return base_price * (1 + change)

    def generate_signals_aggressive(self, portfolio: Dict) -> List[Dict]:
        """Генерация сигналов - АГРЕССИВНО, постоянно"""
        signals = []
        strategy = portfolio['config']

        # Генерируем сигнал постоянно (80% шанс)
        if random.random() < 0.8:
            current_price = self.get_realistic_price(portfolio['ticker'])

            # Определяем направление на основе win_rate
            if random.random() < strategy['win_rate']:
                action = 'BUY'
                expected_pnl = random.uniform(0.001, 0.008)  # 0.1% - 0.8% прибыли
            else:
                action = 'SELL'
                expected_pnl = random.uniform(-0.005, -0.001)  # -0.5% - -0.1% убытка

            signals.append({
                'ticker': portfolio['ticker'],
                'strategy': strategy['strategy'],
                'action': action,
                'price': current_price,
                'confidence': strategy['win_rate'],
                'expected_pnl': expected_pnl
            })

        return signals

    def execute_trade(self, portfolio: Dict, signal: Dict) -> Dict:
        """Исполнение сделки"""
        trade_id = f"trade_{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{portfolio['id']}"

        # Размер позиции - 3% от капитала
        capital = portfolio['current_capital']
        position_size = capital * 0.03
        quantity = int(position_size / signal['price'])

        if quantity < 1:
            quantity = 1

        trade = {
            'trade_id': trade_id,
            'portfolio_id': portfolio['id'],
            'ticker': signal['ticker'],
            'strategy': signal['strategy'],
            'action': signal['action'],
            'entry_price': signal['price'],
            'entry_time': datetime.now().isoformat(),
            'quantity': quantity,
            'status': 'OPEN',
            'expected_pnl': signal.get('expected_pnl', 0)
        }

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO trades_history
            (trade_id, portfolio_id, ticker, strategy, action, entry_price, entry_time, quantity, status, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            trade['trade_id'], trade['portfolio_id'], trade['ticker'],
            trade['strategy'], trade['action'], trade['entry_price'],
            trade['entry_time'], trade['quantity'], trade['status'],
            json.dumps({'confidence': signal['confidence']})
        ))

        conn.commit()
        conn.close()

        self.logger.info(f"📈 СДЕЛКА: {trade['action']} {quantity} {trade['ticker']} @ {trade['entry_price']:.2f} | {portfolio['name']}")

        return trade

    def close_trade_with_pnl(self, trade: Dict, portfolio: Dict):
        """Закрытие сделки с PnL"""
        # Симулируем цену закрытия с небольшим изменением
        price_variation = random.uniform(-0.003, 0.003)  # ±0.3%
        exit_price = trade['entry_price'] * (1 + price_variation)

        # Рассчитаем PnL
        if trade['action'] == 'BUY':
            pnl = (exit_price - trade['entry_price']) * trade['quantity']
        else:
            pnl = (trade['entry_price'] - exit_price) * trade['quantity']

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
                updated_at = ?
            WHERE portfolio_id = ?
        """, (
            1 if pnl > 0 else 0,
            1 if pnl < 0 else 0,
            pnl, pnl,
            datetime.now().isoformat(),
            portfolio['id']
        ))

        conn.commit()
        conn.close()

        portfolio['current_capital'] += pnl

        result = "✅ ПРИБЫЛЬ" if pnl > 0 else "❌ УБЫТОК"
        self.logger.info(f"📊 ЗАКРЫТИЕ: {result} {pnl:+.2f} руб. | {portfolio['name']} | Капитал: {portfolio['current_capital']:.2f}")

    def run_aggressive_trading(self):
        """АГРЕССИВНАЯ торговля - сделки каждые 20 секунд (частота снижена в 2 раза)"""
        self.logger.info("=" * 80)
        self.logger.info("🚀 ЗАПУСК АГРЕССИВНОЙ ТОРГОВЛИ 41 ПОРТФЕЛЯ")
        self.logger.info(f"⏰ Начало: {datetime.now().strftime('%H:%M:%S')}")
        self.logger.info(f"⏰ Конец: 18:00:00")
        self.logger.info("⚡ Сделки каждые 20 секунд, закрытие через 60-120 сек (частота снижена в 2 раза)")
        self.logger.info("=" * 80)

        portfolios = self.create_portfolios()
        open_trades = []
        trade_counter = 0
        last_summary_time = datetime.now()

        try:
            while True:
                now = datetime.now()
                current_time = now.time()

                # Проверка времени
                if current_time >= self.end_time:
                    self.logger.info("⏰ 18:00 - Завершение торговой сессии")
                    break

                # Каждые 20 секунд - новые сделки (снижена частота в 2 раза)
                if int(now.timestamp()) % 20 == 0:
                    self.logger.info(f"\n{'=' * 60}")
                    self.logger.info(f"🔄 Цикл сделок: {now.strftime('%H:%M:%S')}")
                    self.logger.info(f"{'=' * 60}")

                    # Генерируем сигналы для всех портфелей
                    for portfolio in portfolios:
                        signals = self.generate_signals_aggressive(portfolio)

                        for signal in signals:
                            trade = self.execute_trade(portfolio, signal)
                            open_trades.append({
                                'trade': trade,
                                'portfolio': portfolio,
                                'open_time': now
                            })
                            trade_counter += 1

                    self.logger.info(f"📊 Новых сделок: {len([s for p in portfolios for s in self.generate_signals_aggressive(p)])}")
                    self.logger.info(f"📊 Открыто позиций: {len(open_trades)}")
                    self.logger.info(f"📊 Всего сделок сессия: {trade_counter}")

                # Каждые 60 секунд - закрываем часть сделок
                if int(now.timestamp()) % 60 == 0:
                    trades_to_close = [t for t in open_trades if random.random() < 0.6]  # 60% сделок

                    if trades_to_close:
                        self.logger.info(f"\n🔄 Закрытие {len(trades_to_close)} сделок...")

                        for item in trades_to_close:
                            self.close_trade_with_pnl(item['trade'], item['portfolio'])
                            open_trades.remove(item)

                # Каждую минуту - статистика
                if (now - last_summary_time).seconds >= 60:
                    self.show_quick_summary()
                    last_summary_time = now

                # Ждем 1 секунду
                time_module.sleep(1)

        except KeyboardInterrupt:
            self.logger.info("\n⚠️ Прерывание пользователем")

        finally:
            # Закрываем все сделки
            self.logger.info(f"\n🔄 Закрытие оставшихся {len(open_trades)} сделок...")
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
            self.logger.info(f"\n📊 СТАТИСТИКА: Сделок: {row[0]} | Прибыль: {row[1]} | Убыток: {row[2]} | PnL: {row[3]:+.2f} руб.")

        conn.close()

    def generate_final_report(self):
        """Финальный отчет"""
        self.logger.info("\n" + "=" * 80)
        self.logger.info("📊 ФИНАЛЬНЫЙ ОТЧЕТ")
        self.logger.info("=" * 80)

        conn = sqlite3.connect(self.db_path)

        # Все сделки
        all_trades = pd.read_sql_query("SELECT * FROM trades_history ORDER BY entry_time DESC", conn)

        # Статистика портфелей
        portfolio_stats = pd.read_sql_query("""
            SELECT
                portfolio_id,
                portfolio_name,
                initial_capital,
                current_capital,
                total_trades,
                profitable_trades,
                losing_trades,
                total_pnl,
                ROUND(current_capital / initial_capital * 100 - 100, 2) as return_pct,
                ROUND(CAST(profitable_trades AS REAL) / total_trades * 100, 2) as win_rate
            FROM portfolio_stats
            ORDER BY total_pnl DESC
        """, conn)

        # Сохранение
        report_dir = self.base_dir / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        all_trades.to_csv(report_dir / f"all_trades_{timestamp}.csv", index=False)
        portfolio_stats.to_csv(report_dir / f"portfolio_stats_{timestamp}.csv", index=False)

        # Вывод ТОП-20
        print("\n🏆 ТОП-20 ПОРТФЕЛЕЙ:")
        print("-" * 100)
        print(portfolio_stats.head(20).to_string(index=False))

        print("\n⚠️ ХУДШИЕ 20 ПОРТФЕЛЕЙ:")
        print("-" * 100)
        print(portfolio_stats.tail(20).to_string(index=False))

        print(f"\n✅ Отчеты сохранены: {report_dir}")

        conn.close()


if __name__ == "__main__":
    trader = AggressivePortfolioTrader()
    trader.run_aggressive_trading()
