#!/usr/bin/env python3
"""
API сервер для Final Enhanced системы на порту 5004
"""

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import pandas as pd
from datetime import datetime
from pathlib import Path

app = Flask(__name__)
CORS(app)

BASE_DIR = Path("/Users/svd/startTwo")
DB_PATH = BASE_DIR / "trading_state_final.db"

def get_realtime_stats():
    """Получить актуальную статистику"""
    if not DB_PATH.exists():
        return {"error": "Database not found"}

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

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
            win_rate,
            consecutive_wins,
            consecutive_losses,
            max_consecutive_wins,
            max_consecutive_losses,
            ROUND(current_capital / initial_capital * 100 - 100, 2) as return_pct
        FROM portfolio_stats
        WHERE total_trades > 0
        ORDER BY total_pnl DESC
    """)

    portfolios = [dict(row) for row in cursor.fetchall()]

    def extract_ticker_strategy(portfolio_name):
        parts = portfolio_name.split('_')
        if len(parts) >= 4:
            ticker = parts[2]
            strategy = '_'.join(parts[3:])
        else:
            ticker = 'UNKNOWN'
            strategy = 'SMA_5_15'
        return ticker, strategy

    for p in portfolios:
        p['ticker'], p['strategy'] = extract_ticker_strategy(p['portfolio_name'])

    total_stats = {
        'total_portfolios': len(portfolios),
        'profitable_portfolios': len([p for p in portfolios if p['total_pnl'] > 0]),
        'losing_portfolios': len([p for p in portfolios if p['total_pnl'] < 0]),
        'total_trades': sum(p['total_trades'] for p in portfolios),
        'total_pnl': sum(p['total_pnl'] for p in portfolios),
        'initial_capital': sum(p['initial_capital'] for p in portfolios),
        'current_capital': sum(p['current_capital'] for p in portfolios),
        'profitable_trades': sum(p['profitable_trades'] for p in portfolios),
        'losing_trades': sum(p['losing_trades'] for p in portfolios),
        'max_consecutive_wins': max([p.get('max_consecutive_wins', 0) for p in portfolios]),
        'max_consecutive_losses': max([p.get('max_consecutive_losses', 0) for p in portfolios])
    }

    conn.close()

    return {'portfolios': portfolios, 'stats': total_stats}

@app.route('/api/stats')
def api_stats():
    stats = get_realtime_stats()
    return jsonify(stats)

@app.route('/api/commission')
def api_commission():
    if not DB_PATH.exists():
        return jsonify({"error": "Database not found"})

    conn = sqlite3.connect(DB_PATH)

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
        'avg_commission': float(total_commission / len(df)) if len(df) > 0 else 0,
    }

    conn.close()
    return jsonify(stats)

@app.route('/')
def index():
    html_path = Path("/Users/svd/startOne/detailed_trades_report_live.html")
    return send_from_directory(html_path.parent, html_path.name)

if __name__ == '__main__':
    print("🚀 Final Enhanced API Server запущен на http://localhost:5004")
    print("📊 Endpoints:")
    print("   GET /api/stats - статистика")
    print("   GET /api/commission - комиссии")
    print("   GET / - дашборд")
    print()
    app.run(host='0.0.0.0', port=5004, debug=False)
