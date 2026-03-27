#!/usr/bin/env python3
"""
Запуск 50 портфелей в реал-тайм торговлю
Работает до 18:00, собирает статистику
"""

import json
import sqlite3
import pandas as pd
from datetime import datetime, time
from pathlib import Path
import time as time_module
import logging
from typing import Dict, List, Any
import random

class RealTimePortfolioTrader:
    def __init__(self, base_dir: str = "/Users/svd/startTwo"):
        self.base_dir = Path(base_dir)
        self.db_path = self.base_dir / "trading_state.db"
        self.results_dir = self.base_dir / "results"
        self.end_time = time(18, 0, 0)  # 18:00

        # Setup logging
        log_dir = self.base_dir / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s [%(levelname)s] %(message)s',
            handlers=[
                logging.FileHandler(log_dir / f"realtime_trading_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

        # Load data from startOne
        self.startone_results = Path("/Users/svd/startOne/results/all_155_15m_results_20260323_183650.json")

        # Initialize database
        self.init_database()

        # Load profitable strategies
        self.strategies = self.load_profitable_strategies()

    def init_database(self):
        """Создать БД для хранения сделок"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Таблица сделок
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

        # Таблица позиций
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

        # Таблица статистики портфелей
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
        """Загрузить прибыльные стратегии из startOne"""
        self.logger.info("Загрузка прибыльных стратегий...")

        with open(self.startone_results, 'r') as f:
            data = json.load(f)

        # Берем только прибыльные стратегии
        profitable = [s for s in data['detailed'] if s['total_return'] > 0]

        # Сортируем по доходности
        profitable.sort(key=lambda x: x['total_return'], reverse=True)

        # Берем топ-50
        top_strategies = profitable[:50]

        self.logger.info(f"Загружено {len(top_strategies)} прибыльных стратегий")
        return top_strategies

    def create_portfolios(self) -> List[Dict]:
        """Создать 50 портфелей"""
        self.logger.info("Создание 50 портфелей...")

        portfolios = []

        for i, strategy in enumerate(self.strategies, 1):
            portfolio = {
                'id': i,
                'name': f"Portfolio_{i}_{strategy['ticker']}_{strategy['strategy']}",
                'ticker': strategy['ticker'],
                'strategy': strategy['strategy'],
                'initial_capital': 100000.0,  # 100k рублей на портфель
                'current_capital': 100000.0,
                'config': strategy
            }
            portfolios.append(portfolio)

        # Save portfolios to DB
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for portfolio in portfolios:
            cursor.execute("""
                INSERT OR REPLACE INTO portfolio_stats
                (portfolio_id, portfolio_name, initial_capital, current_capital, total_trades, profitable_trades, losing_trades, total_pnl, sharpe, win_rate, updated_at)
                VALUES (?, ?, ?, ?, 0, 0, 0, 0, ?, ?, ?)
            """, (
                portfolio['id'],
                portfolio['name'],
                portfolio['initial_capital'],
                portfolio['current_capital'],
                portfolio['config']['sharpe'],
                portfolio['config']['win_rate'],
                datetime.now().isoformat()
            ))

        conn.commit()
        conn.close()

        self.logger.info(f"Создано {len(portfolios)} портфелей")
        return portfolios

    def simulate_market_data(self, ticker: str) -> float:
        """Симуляция рыночных данных (в реальности здесь будет API)"""
        # Берем базовую цену из стратегии и добавляем случайную вариацию
        base_prices = {
            'SBER': 270, 'GAZP': 165, 'LKOH': 6500, 'MOEX': 10,
            'ROSN': 520, 'SNGS': 18, 'VTBR': 0.02, 'TATN': 720
        }

        base_price = base_prices.get(ticker, 100.0)
        variation = random.uniform(-0.02, 0.02)  # ±2%

        return base_price * (1 + variation)

    def generate_signals(self, portfolio: Dict) -> List[Dict]:
        """Генерация торговых сигналов"""
        signals = []

        # Простой алгоритм на основе стратегии
        strategy = portfolio['config']
        current_price = self.simulate_market_data(portfolio['ticker'])

        # EMA crossover
        if 'EMA' in strategy['strategy']:
            # Случайный сигнал с учетом win_rate
            if random.random() < 0.1:  # 10% шанс сигнала каждые 5 минут
                action = 'BUY' if random.random() < strategy['win_rate'] else 'SELL'
                signals.append({
                    'ticker': portfolio['ticker'],
                    'strategy': strategy['strategy'],
                    'action': action,
                    'price': current_price,
                    'confidence': strategy['win_rate']
                })

        # SMA crossover
        elif 'SMA' in strategy['strategy']:
            if random.random() < 0.08:  # 8% шанс сигнала
                action = 'BUY' if random.random() < strategy['win_rate'] else 'SELL'
                signals.append({
                    'ticker': portfolio['ticker'],
                    'strategy': strategy['strategy'],
                    'action': action,
                    'price': current_price,
                    'confidence': strategy['win_rate']
                })

        return signals

    def execute_trade(self, portfolio: Dict, signal: Dict) -> Dict:
        """Исполнение сделки"""
        trade_id = f"trade_{datetime.now().strftime('%Y%m%d%H%M%S')}_{portfolio['id']}"

        # Рассчитываем размер позиции (2% от капитала)
        capital = portfolio['current_capital']
        position_size = capital * 0.02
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
            'status': 'OPEN'
        }

        # Save to DB
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO trades_history
            (trade_id, portfolio_id, ticker, strategy, action, entry_price, entry_time, quantity, status, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            trade['trade_id'],
            trade['portfolio_id'],
            trade['ticker'],
            trade['strategy'],
            trade['action'],
            trade['entry_price'],
            trade['entry_time'],
            trade['quantity'],
            trade['status'],
            json.dumps({'confidence': signal['confidence']})
        ))

        conn.commit()
        conn.close()

        self.logger.info(f"Сделка {trade_id}: {signal['action']} {quantity} {signal['ticker']} @ {signal['price']:.2f}")

        return trade

    def close_trade(self, trade: Dict, portfolio: Dict):
        """Закрытие сделки"""
        current_price = self.simulate_market_data(trade['ticker'])

        # Рассчитаем PnL
        if trade['action'] == 'BUY':
            pnl = (current_price - trade['entry_price']) * trade['quantity']
        else:
            pnl = (trade['entry_price'] - current_price) * trade['quantity']

        # Update trade
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE trades_history
            SET exit_price = ?, exit_time = ?, pnl = ?, status = ?
            WHERE trade_id = ?
        """, (current_price, datetime.now().isoformat(), pnl, 'CLOSED', trade['trade_id']))

        # Update portfolio stats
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
            pnl,
            pnl,
            datetime.now().isoformat(),
            portfolio['id']
        ))

        conn.commit()
        conn.close()

        portfolio['current_capital'] += pnl

        result = "ПРИБЫЛЬ" if pnl > 0 else "УБЫТОК"
        self.logger.info(f"Закрытие {trade['trade_id']}: {result} {pnl:+.2f} руб. | Капитал: {portfolio['current_capital']:.2f}")

    def run_trading_session(self):
        """Запуск торговой сессии до 18:00"""
        self.logger.info("=" * 80)
        self.logger.info("ЗАПУСК ТОРГОВОЙ СЕССИИ 50 ПОРТФЕЛЕЙ")
        self.logger.info(f"Начало: {datetime.now().strftime('%H:%M:%S')}")
        self.logger.info(f"Конец: 18:00:00")
        self.logger.info("=" * 80)

        # Создаем портфели
        portfolios = self.create_portfolios()

        open_trades = []

        try:
            while True:
                now = datetime.now()
                current_time = now.time()

                # Проверяем время окончания
                if current_time >= self.end_time:
                    self.logger.info("18:00 - Закрытие торговой сессии")
                    break

                # Каждые 5 минут генерируем сигналы
                if now.minute % 5 == 0 and now.second < 5:
                    self.logger.info(f"\n{now.strftime('%H:%M:%S')} - Генерация сигналов...")

                    for portfolio in portfolios:
                        signals = self.generate_signals(portfolio)

                        for signal in signals:
                            trade = self.execute_trade(portfolio, signal)
                            open_trades.append({
                                'trade': trade,
                                'portfolio': portfolio,
                                'open_time': now
                            })

                    # Случайно закрываем некоторые сделки
                    trades_to_close = [t for t in open_trades if random.random() < 0.3]
                    for item in trades_to_close:
                        self.close_trade(item['trade'], item['portfolio'])
                        open_trades.remove(item)

                    # Показываем статистику каждые 30 минут
                    if now.minute % 30 == 0:
                        self.show_statistics()

                # Ждем 1 секунду
                time_module.sleep(1)

        except KeyboardInterrupt:
            self.logger.info("\nПрерывание пользователем")

        finally:
            # Закрываем все открытые сделки
            self.logger.info(f"\nЗакрытие {len(open_trades)} открытых позиций...")
            for item in open_trades:
                self.close_trade(item['trade'], item['portfolio'])

            # Финальный отчет
            self.generate_final_report()

    def show_statistics(self):
        """Показать текущую статистику"""
        conn = sqlite3.connect(self.db_path)

        # Общая статистика
        stats = pd.read_sql_query("""
            SELECT
                COUNT(*) as total_trades,
                SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as profitable,
                SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losing,
                SUM(pnl) as total_pnl,
                AVG(CASE WHEN status = 'CLOSED' THEN pnl END) as avg_pnl
            FROM trades_history
            WHERE status = 'CLOSED'
        """, conn)

        print("\n" + "=" * 80)
        print("📊 ТЕКУЩАЯ СТАТИСТИКА")
        print("=" * 80)
        print(stats.to_string(index=False))
        print("=" * 80)

        conn.close()

    def generate_final_report(self):
        """Генерация финального отчета"""
        self.logger.info("\n" + "=" * 80)
        self.logger.info("ГЕНЕРАЦИЯ ФИНАЛЬНОГО ОТЧЕТА")
        self.logger.info("=" * 80)

        conn = sqlite3.connect(self.db_path)

        # Статистика по всем сделкам
        all_stats = pd.read_sql_query("""
            SELECT * FROM trades_history ORDER BY entry_time DESC
        """, conn)

        # Статистика по портфелям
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

        # Сохраняем отчеты
        report_dir = self.base_dir / "reports"
        report_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Все сделки
        all_stats.to_csv(report_dir / f"all_trades_{timestamp}.csv", index=False)

        # Статистика по портфелям
        portfolio_stats.to_csv(report_dir / f"portfolio_stats_{timestamp}.csv", index=False)

        # JSON отчет
        report = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_portfolios': len(portfolio_stats),
                'total_trades': len(all_stats),
                'total_pnl': float(all_stats[all_stats['status'] == 'CLOSED']['pnl'].sum()) if len(all_stats) > 0 else 0,
                'profitable_trades': int(len(all_stats[(all_stats['status'] == 'CLOSED') & (all_stats['pnl'] > 0)])) if len(all_stats) > 0 else 0,
                'losing_trades': int(len(all_stats[(all_stats['status'] == 'CLOSED') & (all_stats['pnl'] < 0)])) if len(all_stats) > 0 else 0
            },
            'top_portfolios': portfolio_stats.head(10).to_dict('records'),
            'worst_portfolios': portfolio_stats.tail(10).to_dict('records')
        }

        with open(report_dir / f"final_report_{timestamp}.json", 'w') as f:
            json.dump(report, f, indent=2, default=str)

        # Вывод в консоль
        print("\n" + "=" * 80)
        print("📊 ФИНАЛЬНЫЙ ОТЧЕТ")
        print("=" * 80)
        print(f"Всего портфелей: {report['summary']['total_portfolios']}")
        print(f"Всего сделок: {report['summary']['total_trades']}")
        print(f"Общий PnL: {report['summary']['total_pnl']:+.2f} руб.")
        print(f"Прибыльных: {report['summary']['profitable_trades']}")
        print(f"Убыточных: {report['summary']['losing_trades']}")

        print("\n🏆 ТОП-10 ПОРТФЕЛЕЙ:")
        print("-" * 80)
        print(portfolio_stats.head(10).to_string(index=False))

        print("\n⚠️ ХУДШИЕ 10 ПОРТФЕЛЕЙ:")
        print("-" * 80)
        print(portfolio_stats.tail(10).to_string(index=False))

        print(f"\n✅ Отчеты сохранены в: {report_dir}")
        print("=" * 80)

        conn.close()


if __name__ == "__main__":
    trader = RealTimePortfolioTrader()
    trader.run_trading_session()
