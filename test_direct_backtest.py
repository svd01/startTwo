import pandas as pd
from backtesting import Backtest, Strategy
from backtesting.lib import crossover

# Загрузка
df = pd.read_csv('data/historical/SBER.csv')
df['date'] = pd.to_datetime(df['date'])
df = df.set_index('date')
df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'})

# Тестовый период (walk-forward test)
test_df = df.loc['2023-10-16':'2024-07-01'].copy().reset_index()

print(f"Данные: {len(test_df)} дней")
print(f"Columns: {list(test_df.columns)}")
print(f"Index type: {type(test_df.index)}")

# Стратегия
class TestStrategy(Strategy):
    fast = 10
    slow = 30
    tp_pct = 0.04
    sl_pct = 0.02

    def init(self):
        self.ema_fast = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.fast), adjust=False).mean())
        self.ema_slow = self.I(lambda: pd.Series(self.data.Close).ewm(span=int(self.slow), adjust=False).mean())

    def next(self):
        if crossover(self.ema_fast, self.ema_slow):
            self.buy(size=0.95)
            self.tp = self.data.Close * (1 + self.tp_pct)
            self.sl = self.data.Close * (1 - self.sl_pct)

        elif crossover(self.ema_slow, self.ema_fast):
            self.position.close()
            self.sell(size=0.95)
            self.tp = self.data.Close * (1 - self.tp_pct)
            self.sl = self.data.Close * (1 + self.sl_pct)

# Запуск
try:
    bt = Backtest(test_df, TestStrategy, cash=10000, commission=0.0005, exclusive_orders=True)
    stats = bt.run()

    print(f"\n✅ Бэктест успешен:")
    print(f"  Trades: {stats['# Trades']}")
    print(f"  Return: {stats['Return [%]']:.2f}%")
    print(f"  Sharpe: {stats['Sharpe Ratio']:.2f}")
    print(f"  Win Rate: {stats['Win Rate [%]']:.2f}%")
except Exception as e:
    print(f"\n❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()
