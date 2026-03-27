import pandas as pd

# Загрузка
df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')
df = df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# Тестовый период walk-forward
test_df = df.loc['2023-10-16':'2024-07-01'].copy()

print(f"Период: {test_df.index.min()} to {test_df.index.max()}")
print(f"Дней: {len(test_df)}")
print(f"\nЦена:")
print(f"  Start: {test_df['Close'].iloc[0]:.2f}")
print(f"  End: {test_df['Close'].iloc[-1]:.2f}")
print(f"  Min: {test_df['Close'].min():.2f}")
print(f"  Max: {test_df['Close'].max():.2f}")
print(f"  Change: {(test_df['Close'].iloc[-1] / test_df['Close'].iloc[0] - 1) * 100:.2f}%")

# EMA
ema_10 = test_df['Close'].ewm(span=10, adjust=False).mean()
ema_30 = test_df['Close'].ewm(span=30, adjust=False).mean()

# Crossover
crossover_up = (ema_10 > ema_30) & (ema_10.shift(1) <= ema_30.shift(1))
crossover_down = (ema_10 < ema_30) & (ema_10.shift(1) >= ema_30.shift(1))

print(f"\nEMA(10,30) crossover:")
print(f"  UP сигналов: {crossover_up.sum()}")
print(f"  DOWN сигналов: {crossover_down.sum()}")
print(f"  Всего: {crossover_up.sum() + crossover_down.sum()}")

if crossover_up.sum() + crossover_down.sum() == 0:
    print(f"\n❌ НЕТ CROSSOVER СИГНАЛОВ! Походу это причина.")
else:
    print(f"\n✅ Есть сигналы, проблема в другом.")
