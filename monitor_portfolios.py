#!/usr/bin/env python3
"""
Мониторинг 50+ портфелей в реал-тайме
Запуск: python3 monitor_portfolios.py
"""

import json
import sqlite3
import pandas as pd
from datetime import datetime
from pathlib import Path
import time

class PortfolioMonitor:
    def __init__(self):
        self.base_dir = Path("/Users/svd/startTwo")
        self.db_path = Path(".moex_trader_ultimate/trading_state.db")
        self.results_dir = self.base_dir / "optimization_system" / "results"

    def check_optimization_status(self):
        """Проверка статуса оптимизации"""
        logs_dir = self.base_dir / "logs"
        latest_log = sorted(logs_dir.glob("*.log"))[-1] if logs_dir.exists() else None

        if latest_log:
            with open(latest_log, 'r') as f:
                lines = f.readlines()
                if lines:
                    last_line = lines[-1]
                    return last_line.strip()
        return "Нет данных"

    def get_portfolios_from_results(self):
        """Загрузка портфелей из результатов оптимизации"""
        portfolios_file = self.results_dir / "portfolios" / "portfolios.json"

        if portfolios_file.exists():
            with open(portfolios_file, 'r') as f:
                data = json.load(f)
                return data.get('portfolios', [])
        return []

    def get_trades_from_db(self):
        """Получение сделок из БД"""
        if not self.db_path.exists():
            return []

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        cursor = conn.execute("""
            SELECT * FROM trades_history
            ORDER BY entry_time DESC
            LIMIT 100
        """)

        trades = [dict(row) for row in cursor]
        conn.close()

        return trades

    def get_positions(self):
        """Получение текущих позиций"""
        if not self.db_path.exists():
            return []

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        cursor = conn.execute("SELECT * FROM positions")
        positions = [dict(row) for row in cursor]
        conn.close()

        return positions

    def display_dashboard(self):
        """Отображение дашборда"""
        print("\n" + "="*80)
        print("📊 МОНИТОРИНГ 50+ ПОРТФЕЛЕЙ В РЕАЛ-ТАЙМ")
        print("="*80)
        print(f"🕐 Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # Статус оптимизации
        print("🔄 СТАТУС ОПТИМИЗАЦИИ:")
        print("-" * 80)
        status = self.check_optimization_status()
        print(f"{status}")
        print()

        # Портфели
        portfolios = self.get_portfolios_from_results()
        if portfolios:
            print(f"📁 ПОРТФЕЛЕЙ: {len(portfolios)}")
            print("-" * 80)
            for i, portfolio in enumerate(portfolios[:10], 1):
                print(f"{i}. {portfolio.get('name', 'N/A')}: "
                      f"{portfolio.get('strategy_count', 0)} стратегий, "
                      f"{portfolio.get('ticker_count', 0)} тикеров")
            if len(portfolios) > 10:
                print(f"... и еще {len(portfolios) - 10} портфелей")
        else:
            print("⚠️  Портфели еще не созданы")
        print()

        # Текущие позиции
        positions = self.get_positions()
        if positions:
            print(f"💼 ТЕКУЩИЕ ПОЗИЦИИ: {len(positions)}")
            print("-" * 80)
            for pos in positions:
                ticker = pos.get('ticker', 'N/A')
                qty = pos.get('quantity', 0)
                entry = pos.get('entry_price', 0)
                sl = pos.get('stop_loss', 'N/A')
                tp = pos.get('take_profit', 'N/A')

                print(f"  {ticker}: {qty} шт. @ {entry} | SL: {sl} | TP: {tp}")
        else:
            print("💼 Нет открытых позиций")
        print()

        # Последние сделки
        trades = self.get_trades_from_db()
        if trades:
            print(f"📈 ПОСЛЕДНИЕ СДЕЛКИ: {len(trades)}")
            print("-" * 80)
            for trade in trades[:10]:
                ticker = trade.get('ticker', 'N/A')
                action = trade.get('action', 'N/A')
                price = trade.get('entry_price', 0)
                qty = trade.get('quantity', 0)
                time = trade.get('entry_time', 'N/A')[:19]
                status = trade.get('status', 'N/A')

                print(f"  {time} | {ticker} | {action} {qty}@{price} | {status}")
        else:
            print("📈 Сделок нет")
        print()

    def run_monitoring(self, interval=60):
        """Запуск мониторинга"""
        try:
            while True:
                self.display_dashboard()
                print(f"⏰ Следующее обновление через {interval} сек...")
                print("Нажмите Ctrl+C для выхода")
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\n👋 Мониторинг остановлен")

if __name__ == "__main__":
    monitor = PortfolioMonitor()

    # Одиночный запуск
    monitor.display_dashboard()

    # Или постоянный мониторинг (раскомментируйте):
    # monitor.run_monitoring(interval=60)