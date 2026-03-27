#!/usr/bin/env python3
"""
API сервер для ULTIMATE REAL системы
Порт: 5005
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
CORS(app)

DB_PATH = "/Users/svd/startTwo/trading_state_ultimate_real.db"

def get_db_connection():
    """Создать подключение к БД"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/api/stats')
def api_stats():
    """Получить статистику всех портфелей"""
    try:
        conn = get_db_connection()

        # Общая статистика
        stats = conn.execute("""
            SELECT
                COUNT(*) as total_trades,
                SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as profitable_count,
                SUM(CASE WHEN pnl <= 0 THEN 1 ELSE 0 END) as losing_count
            FROM trades_history
            WHERE status = 'CLOSED'
        """).fetchone()

        # Статистика по портфелям
        portfolios_df = pd.read_sql_query("""
            SELECT
                ps.portfolio_id,
                ps.portfolio_name,
                COALESCE(th.ticker, 'N/A') as ticker,
                COALESCE(th.strategy, 'N/A') as strategy,
                ps.total_trades,
                ps.profitable_trades,
                ps.losing_trades,
                ps.total_pnl,
                ps.win_rate,
                ROUND(ps.current_capital / ps.initial_capital * 100 - 100, 2) as return_pct,
                ps.consecutive_wins,
                ps.consecutive_losses,
                ps.real_price_trades
            FROM portfolio_stats ps
            LEFT JOIN (
                SELECT DISTINCT portfolio_id, ticker, strategy
                FROM trades_history
            ) th ON ps.portfolio_id = th.portfolio_id
            ORDER BY ps.total_pnl DESC
        """, conn)

        conn.close()

        # Преобразуем в список словарей
        portfolios = portfolios_df.to_dict('records')

        return jsonify({
            'stats': {
                'total_trades': stats['total_trades'] or 0,
                'profitable_count': stats['profitable_count'] or 0,
                'losing_count': stats['losing_count'] or 0
            },
            'portfolios': portfolios,
            'updated_at': datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/commission')
def api_commission():
    """Расчитать комиссии и PnL"""
    try:
        conn = get_db_connection()

        df = pd.read_sql_query("""
            SELECT
                trade_id,
                entry_price,
                exit_price,
                quantity,
                pnl,
                is_real_price
            FROM trades_history
            WHERE status = 'CLOSED'
        """, conn)

        conn.close()

        if df.empty:
            return jsonify({
                'total_volume': 0,
                'total_commission': 0,
                'gross_pnl': 0,
                'net_pnl': 0,
                'total_trades': 0,
                'profitable_count': 0,
                'losing_count': 0
            })

        # Комиссия 0.03%
        commission_rate = 0.0003

        df['entry_volume'] = df['entry_price'] * df['quantity']
        df['exit_volume'] = df['exit_price'] * df['quantity']
        df['commission'] = (df['entry_volume'] + df['exit_volume']) * commission_rate

        total_volume = (df['entry_volume'] + df['exit_volume']).sum()
        total_commission = df['commission'].sum()
        gross_pnl = df['pnl'].sum()
        net_pnl = gross_pnl - total_commission

        return jsonify({
            'total_volume': round(total_volume, 2),
            'total_commission': round(total_commission, 2),
            'gross_pnl': round(gross_pnl, 2),
            'net_pnl': round(net_pnl, 2),
            'total_trades': len(df),
            'profitable_count': int((df['pnl'] > 0).sum()),
            'losing_count': int((df['pnl'] <= 0).sum()),
            'real_price_trades': int(df['is_real_price'].sum())
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/trades')
def api_trades():
    """Получить последние сделки"""
    try:
        limit = request.args.get('limit', 50, type=int)

        conn = get_db_connection()
        trades_df = pd.read_sql_query(f"""
            SELECT
                trade_id,
                portfolio_name,
                ticker,
                strategy,
                action,
                entry_price,
                exit_price,
                quantity,
                pnl,
                entry_time,
                exit_time,
                status,
                is_real_price
            FROM trades_history
            ORDER BY entry_time DESC
            LIMIT {limit}
        """, conn)
        conn.close()

        return jsonify({
            'trades': trades_df.to_dict('records'),
            'count': len(trades_df)
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/real_price_stats')
def api_real_price_stats():
    """Статистика по реальным ценам"""
    try:
        conn = get_db_connection()

        stats = conn.execute("""
            SELECT
                COUNT(*) as total_trades,
                SUM(CASE WHEN is_real_price = 1 THEN 1 ELSE 0 END) as real_price_count,
                SUM(CASE WHEN is_real_price = 1 THEN pnl ELSE 0 END) as real_pnl,
                SUM(CASE WHEN is_real_price = 0 THEN pnl ELSE 0 END) as simulated_pnl
            FROM trades_history
            WHERE status = 'CLOSED'
        """).fetchone()

        conn.close()

        return jsonify({
            'total_trades': stats['total_trades'] or 0,
            'real_price_count': stats['real_price_count'] or 0,
            'real_pnl': round(stats['real_pnl'] or 0, 2),
            'simulated_pnl': round(stats['simulated_pnl'] or 0, 2),
            'real_price_pct': round((stats['real_price_count'] or 0) / max(stats['total_trades'] or 1, 1) * 100, 1)
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health')
def api_health():
    """Health check"""
    try:
        conn = get_db_connection()
        count = conn.execute("SELECT COUNT(*) FROM trades_history").fetchone()[0]
        conn.close()

        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'total_trades': count
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

if __name__ == '__main__':
    print("🚀 API сервер ULTIMATE REAL запускается на порту 5005...")
    print("📊 Dashboard: http://localhost:5004 (update to 5005)")
    print("🔗 Endpoints:")
    print("   - /api/stats")
    print("   - /api/commission")
    print("   - /api/trades")
    print("   - /api/real_price_stats")
    print("   - /api/health")
    app.run(host='0.0.0.0', port=5005, debug=False)
