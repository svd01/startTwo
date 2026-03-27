#!/usr/bin/env python3
"""
API сервер для реал-тайм данных дашборда
Запуск: python3 api_server.py
"""

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import json
from datetime import datetime
from pathlib import Path
import threading
import time
import pandas as pd

app = Flask(__name__)
CORS(app)

BASE_DIR = Path("/Users/svd/startTwo")
DB_PATH = BASE_DIR / "trading_state_optimized.db"

def get_realtime_stats():
    """Получить актуальную статистику из БД"""
    if not DB_PATH.exists():
        return {"error": "Database not found"}

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Статистика по портфелям
    cursor = conn.execute("""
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
        WHERE total_trades > 0
        ORDER BY total_pnl DESC
    """)

    portfolios = [dict(row) for row in cursor.fetchall()]

    # Извлекаем ticker и strategy
    def extract_ticker_strategy(portfolio_name):
        parts = portfolio_name.split('_')
        if len(parts) >= 4:
            ticker = parts[2]
            strategy = '_'.join(parts[3:])
        else:
            ticker = parts[2] if len(parts) > 2 else 'UNKNOWN'
            strategy = 'SMA_5_15'
        return ticker, strategy

    for p in portfolios:
        p['ticker'], p['strategy'] = extract_ticker_strategy(p['portfolio_name'])

    # Общая статистика
    total_stats = {
        'total_portfolios': len(portfolios),
        'profitable_portfolios': len([p for p in portfolios if p['total_pnl'] > 0]),
        'losing_portfolios': len([p for p in portfolios if p['total_pnl'] < 0]),
        'total_trades': sum(p['total_trades'] for p in portfolios),
        'total_pnl': sum(p['total_pnl'] for p in portfolios),
        'initial_capital': sum(p['initial_capital'] for p in portfolios),
        'current_capital': sum(p['current_capital'] for p in portfolios),
        'profitable_trades': sum(p['profitable_trades'] for p in portfolios),
        'losing_trades': sum(p['losing_trades'] for p in portfolios)
    }

    conn.close()

    return {'portfolios': portfolios, 'stats': total_stats}

@app.route('/api/stats')
def api_stats():
    """API endpoint для статистики"""
    stats = get_realtime_stats()
    return jsonify(stats)

@app.route('/api/commission')
def api_commission():
    """API endpoint для комиссии"""
    if not DB_PATH.exists():
        return jsonify({"error": "Database not found"})

    conn = sqlite3.connect(DB_PATH)

    # Все закрытые сделки
    df = pd.read_sql_query("""
        SELECT
            ticker,
            strategy,
            action,
            entry_price,
            exit_price,
            quantity,
            pnl,
            status
        FROM trades_history
        WHERE status = 'CLOSED'
    """, conn)

    commission_rate = 0.0003

    df['entry_volume'] = df['entry_price'] * df['quantity']
    df['exit_volume'] = df['exit_price'] * df['quantity']
    df['commission'] = (df['entry_volume'] + df['exit_volume']) * commission_rate

    total_volume = (df['entry_volume'] + df['exit_volume']).sum()
    total_commission = df['commission'].sum()
    gross_pnl = df['pnl'].sum()
    net_pnl = gross_pnl - total_commission

    profitable = df[df['pnl'] > 0]
    losing = df[df['pnl'] < 0]

    stats = {
        'total_trades': len(df),
        'total_volume': float(total_volume),
        'gross_pnl': float(gross_pnl),
        'total_commission': float(total_commission),
        'net_pnl': float(net_pnl),
        'profitable_count': len(profitable),
        'losing_count': len(losing),
        'profitable_commission': float(profitable['commission'].sum()),
        'losing_commission': float(losing['commission'].sum()),
        'profitable_gross': float(profitable['pnl'].sum()),
        'losing_gross': float(losing['pnl'].sum()),
        'profitable_net': float(profitable['pnl'].sum() - profitable['commission'].sum()),
        'losing_net': float(losing['pnl'].sum() - losing['commission'].sum()),
        'avg_commission': float(total_commission / len(df)) if len(df) > 0 else 0,
        'commission_rate_pct': float((total_commission / total_volume) * 100) if total_volume > 0 else 0
    }

    conn.close()
    return jsonify(stats)

@app.route('/')
def index():
    """Отдать HTML файл"""
    html_path = Path("/Users/svd/startOne/detailed_trades_report.html")
    return send_from_directory(html_path.parent, html_path.name)

if __name__ == '__main__':
    print("🚀 API Server запущен на http://localhost:5000")
    print("📊 Endpoints:")
    print("   GET /api/stats - статистика портфелей")
    print("   GET /api/commission - статистика комиссий")
    print("   GET / - дашборд")
    print()
    app.run(host='0.0.0.0', port=5001, debug=False)
