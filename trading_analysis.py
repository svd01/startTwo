#!/usr/bin/env python3
"""
Детальный анализ торговых данных из trading_state_ultimate.db
"""

import sqlite3
import pandas as pd
import numpy as np
from collections import defaultdict

# Подключение к базе данных
db_path = '/Users/svd/startTwo/trading_state_ultimate.db'
conn = sqlite3.connect(db_path)

# 1. Загрузка данных
trades_df = pd.read_sql_query("""
    SELECT
        portfolio_id,
        trade_id,
        ticker,
        strategy,
        action,
        entry_price,
        entry_time,
        exit_price,
        exit_time,
        quantity,
        pnl,
        status
    FROM trades_history
    WHERE status = 'CLOSED'
    ORDER BY portfolio_id, entry_time
""", conn)

print("=" * 80)
print("1. АНАЛИЗ СЕРИЙ ПОБЕД/ПОРАЖЕНИЙ")
print("=" * 80)

# Анализ серий для каждого портфеля
streaks_results = []

for pid in trades_df['portfolio_id'].unique():
    portfolio_trades = trades_df[trades_df['portfolio_id'] == pid].sort_values('entry_time')
    wins = (portfolio_trades['pnl'] > 0).astype(int)

    current_streak = 1
    max_win_streak = 0
    max_loss_streak = 0
    win_streaks = []
    loss_streaks = []

    for i in range(1, len(wins)):
        if wins.iloc[i] == wins.iloc[i-1]:
            current_streak += 1
        else:
            if wins.iloc[i-1] == 1:
                win_streaks.append(current_streak)
                max_win_streak = max(max_win_streak, current_streak)
            else:
                loss_streaks.append(current_streak)
                max_loss_streak = max(max_loss_streak, current_streak)
            current_streak = 1

    # Последняя серия
    if wins.iloc[-1] == 1:
        win_streaks.append(current_streak)
        max_win_streak = max(max_win_streak, current_streak)
    else:
        loss_streaks.append(current_streak)
        max_loss_streak = max(max_loss_streak, current_streak)

    streaks_results.append({
        'portfolio_id': pid,
        'max_win_streak': max_win_streak,
        'max_loss_streak': max_loss_streak,
        'avg_win_streak': np.mean(win_streaks) if win_streaks else 0,
        'avg_loss_streak': np.mean(loss_streaks) if loss_streaks else 0
    })

streaks_df = pd.DataFrame(streaks_results)
print("\nТОП-10 портфелей по максимальным сериям побед:")
print(streaks_df.nlargest(10, 'max_win_streak')[['portfolio_id', 'max_win_streak', 'avg_win_streak']].to_string(index=False))

print("\nТОП-10 портфелей по максимальным сериям поражений:")
print(streaks_df.nlargest(10, 'max_loss_streak')[['portfolio_id', 'max_loss_streak', 'avg_loss_streak']].to_string(index=False))

# 2. MOMENTUM EFFECT - влияние серии на следующую сделку
print("\n" + "=" * 80)
print("2. MOMENTUM EFFECT - ВЛИЯНИЕ СЕРИИ НА СЛЕДУЮЩУЮ СДЕЛКУ")
print("=" * 80)

momentum_results = defaultdict(list)

for pid in trades_df['portfolio_id'].unique():
    portfolio_trades = trades_df[trades_df['portfolio_id'] == pid].sort_values('entry_time').reset_index(drop=True)

    for i in range(1, len(portfolio_trades)):
        current_pnl = portfolio_trades.iloc[i]['pnl']
        is_win = current_pnl > 0

        # Считаем предыдущую серию побед
        win_streak = 0
        for j in range(i-1, -1, -1):
            if portfolio_trades.iloc[j]['pnl'] > 0:
                win_streak += 1
            else:
                break

        # Считаем предыдущую серию поражений
        loss_streak = 0
        for j in range(i-1, -1, -1):
            if portfolio_trades.iloc[j]['pnl'] < 0:
                loss_streak += 1
            else:
                break

        if win_streak > 0:
            momentum_results[f'После {min(win_streak, 4)} побед'].append({
                'pnl': current_pnl,
                'is_win': is_win
            })
        elif loss_streak > 0:
            momentum_results[f'После {min(loss_streak, 4)} поражений'].append({
                'pnl': current_pnl,
                'is_win': is_win
            })

print("\nРезультаты сделок после серий:")
for streak_name, results in sorted(momentum_results.items()):
    win_rate = np.mean([r['is_win'] for r in results]) * 100
    avg_pnl = np.mean([r['pnl'] for r in results])
    print(f"{streak_name}: Win Rate = {win_rate:.2f}%, Avg P&L = {avg_pnl:.2f}")

# 3. PARETO PRINCIPLE - распределение прибылей/убытков
print("\n" + "=" * 80)
print("3. PARETO PRINCIPLE - РАСПРЕДЕЛЕНИЕ ПРИБЫЛЕЙ/УБЫТКОВ")
print("=" * 80)

all_profits = trades_df[trades_df['pnl'] > 0]['pnl'].abs().sort_values(ascending=False)
all_losses = trades_df[trades_df['pnl'] < 0]['pnl'].abs().sort_values(ascending=False)

total_profit = all_profits.sum()
total_loss = all_losses.sum()

print("\nПрибыли:")
for pct in [5, 10, 20, 50]:
    n_trades = int(len(all_profits) * pct / 100)
    cumulative_profit = all_profits.head(n_trades).sum()
    print(f"Топ-{pct}% сделок ({n_trades} шт.) = {cumulative_profit/total_profit*100:.2f}% от общей прибыли")

print("\nУбытки:")
for pct in [5, 10, 20, 50]:
    n_trades = int(len(all_losses) * pct / 100)
    cumulative_loss = all_losses.head(n_trades).sum()
    print(f"Топ-{pct}% сделок ({n_trades} шт.) = {cumulative_loss/total_loss*100:.2f}% от общих убытков")

# 4. FAT TAILS ANALYSIS
print("\n" + "=" * 80)
print("4. FAT TAILS ANALYSIS - АНОМАЛЬНО КРУПНЫЕ ПРИБЫЛИ/УБЫТКИ")
print("=" * 80)

print("\nПроцентили прибылей:")
for p in [50, 75, 90, 95, 99]:
    value = np.percentile(all_profits, p)
    print(f"P{p}: {value:.2f}")

print("\nПроцентили убытков:")
for p in [50, 75, 90, 95, 99]:
    value = np.percentile(all_losses, p)
    print(f"P{p}: {value:.2f}")

# Коэффициент асимметрии и эксцесс
print(f"\nКоэффициент асимметрии (skewness) всех P&L: {trades_df['pnl'].skew():.2f}")
print(f"Эксцесс (kurtosis) всех P&L: {trades_df['pnl'].kurtosis():.2f}")

# 5. OPTIMAL STOP LOSS AND TAKE PROFIT
print("\n" + "=" * 80)
print("5. OPTIMAL STOP LOSS И TAKE PROFIT")
print("=" * 80)

trades_df['pnl_pct'] = (trades_df['pnl'].abs() / trades_df['entry_price'] * 100)

wins_pct = trades_df[trades_df['pnl'] > 0]['pnl_pct']
losses_pct = trades_df[trades_df['pnl'] < 0]['pnl_pct']

print("\nTake Profit (процент для прибыльных сделок):")
print(f"Средний: {wins_pct.mean():.2f}%")
print(f"Медиана: {wins_pct.median():.2f}%")
print(f"P75: {wins_pct.quantile(0.75):.2f}%")
print(f"P90: {wins_pct.quantile(0.90):.2f}%")

print("\nStop Loss (процент для убыточных сделок):")
print(f"Средний: {losses_pct.mean():.2f}%")
print(f"Медиана: {losses_pct.median():.2f}%")
print(f"P75: {losses_pct.quantile(0.75):.2f}%")
print(f"P90: {losses_pct.quantile(0.90):.2f}%")

# 6. КОРРЕЛЯЦИОННАЯ МАТРИЦА ПОРТФЕЛЕЙ
print("\n" + "=" * 80)
print("6. КОРРЕЛЯЦИОННАЯ МАТРИЦА ПОРТФЕЛЕЙ")
print("=" * 80)

# Создаем матрицу результатов сделок (1 = победа, 0 = поражение)
portfolio_results = {}
for pid in trades_df['portfolio_id'].unique():
    portfolio_trades = trades_df[trades_df['portfolio_id'] == pid].sort_values('entry_time')
    results = (portfolio_trades['pnl'] > 0).astype(int).values
    portfolio_results[pid] = results

# Находим минимальную длину для корреляции
min_length = min(len(results) for results in portfolio_results.values())

# Создаем DataFrame для корреляции
correlation_data = {}
for pid, results in portfolio_results.items():
    correlation_data[pid] = results[:min_length]

corr_df = pd.DataFrame(correlation_data)
correlation_matrix = corr_df.corr()

# Показываем наиболее коррелированные пары
print("\nТОП-20 пар с высокой корреляцией:")
correlations = []
for i in range(len(correlation_matrix.columns)):
    for j in range(i+1, len(correlation_matrix.columns)):
        pid1 = correlation_matrix.columns[i]
        pid2 = correlation_matrix.columns[j]
        corr_value = correlation_matrix.iloc[i, j]
        correlations.append((pid1, pid2, corr_value))

correlations.sort(key=lambda x: x[2], reverse=True)

for pid1, pid2, corr in correlations[:20]:
    print(f"Портфель {pid1} <-> Портфель {pid2}: {corr:.3f}")

# Средняя корреляция
avg_correlation = np.mean([c[2] for c in correlations])
print(f"\nСредняя корреляция между всеми портфелями: {avg_correlation:.3f}")

# 7. ОПТИМИЗАЦИЯ РИСКА НА СДЕЛКУ
print("\n" + "=" * 80)
print("7. ОПТИМИЗАЦИЯ РИСКА НА СДЕЛКУ")
print("=" * 80)

risk_analysis = []

for pid in trades_df['portfolio_id'].unique():
    portfolio_trades = trades_df[trades_df['portfolio_id'] == pid]

    total_pnl = portfolio_trades['pnl'].sum()
    avg_pnl = portfolio_trades['pnl'].mean()
    std_pnl = portfolio_trades['pnl'].std()

    win_rate = (portfolio_trades['pnl'] > 0).mean() * 100

    avg_win = portfolio_trades[portfolio_trades['pnl'] > 0]['pnl'].mean()
    avg_loss = portfolio_trades[portfolio_trades['pnl'] < 0]['pnl'].mean()

    # Kelly Criterion
    if avg_loss != 0:
        win_prob = win_rate / 100
        loss_prob = 1 - win_prob
        kelly_pct = (win_prob * avg_win - loss_prob * abs(avg_loss)) / abs(avg_win) * 100
    else:
        kelly_pct = 0

    # Risk of Ruin (упрощенный)
    worst_loss = portfolio_trades['pnl'].min()
    capital_requirement = abs(worst_loss) * 10  # 10x worst loss

    risk_analysis.append({
        'portfolio_id': pid,
        'total_pnl': total_pnl,
        'win_rate': win_rate,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'kelly_pct': kelly_pct if kelly_pct > 0 else 0,
        'worst_loss': worst_loss
    })

risk_df = pd.DataFrame(risk_analysis)

print("\nТОП-15 портфелей по критерию Kelly:")
print(risk_df.nlargest(15, 'kelly_pct')[['portfolio_id', 'win_rate', 'avg_win', 'avg_loss', 'kelly_pct']].to_string(index=False))

# 8. РЕКОМЕНДАЦИИ ПО ДИВЕРСИФИКАЦИИ
print("\n" + "=" * 80)
print("8. РЕКОМЕНДАЦИИ ПО ДИВЕРСИФИКАЦИИ")
print("=" * 80)

# Находим портфели с низкой корреляцией
low_corr_pairs = [(pid1, pid2, corr) for pid1, pid2, corr in correlations if corr < 0.3]
low_corr_pairs.sort(key=lambda x: x[2])

print("\nПары с низкой корреляцией (< 0.3) для диверсификации:")
for pid1, pid2, corr in low_corr_pairs[:10]:
    print(f"Портфель {pid1} <-> Портфель {pid2}: {corr:.3f}")

# Кластерный анализ по корреляции
from scipy.cluster.hierarchy import linkage, dendrogram, fcluster
from scipy.spatial.distance import squareform

# Преобразуем корреляцию в расстояние
distance_matrix = 1 - correlation_matrix.abs()
distance_matrix_values = distance_matrix.values
np.fill_diagonal(distance_matrix_values, 0)

# Иерархическая кластеризация
linkage_matrix = linkage(squareform(distance_matrix_values), method='average')
clusters = fcluster(linkage_matrix, t=3, criterion='maxclust')

print("\nКластеры портфелей (по корреляции):")
for cluster_id in range(1, 4):
    cluster_portfolios = [correlation_matrix.columns[i] for i in range(len(clusters)) if clusters[i] == cluster_id]
    print(f"Кластер {cluster_id}: {list(cluster_portfolios)}")

print("\n" + "=" * 80)
print("АНАЛИЗ ЗАВЕРШЕН")
print("=" * 80)

conn.close()
