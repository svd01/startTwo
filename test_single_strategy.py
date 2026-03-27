#!/usr/bin/env python3
"""
Тест одной стратегии для диагностики 0 passed
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path('/Users/svd/startTwo')))
sys.path.insert(0, str(Path('/Users/svd/startTwo/optimization_system')))

import pandas as pd
import yaml
from core.optimizer import StrategyOptimizer
from core.backtest_bt import BacktestEngineBT
from core.walkforward import WalkForwardValidator

# Load config
with open('/Users/svd/startTwo/config.yaml', 'r') as f:
    config = yaml.safe_load(f)

# Load data for one ticker
ticker = "AFLT"
data_dir = Path("/Users/svd/startOne/data/historical")
data_file = data_dir / f"{ticker}.csv"

if not data_file.exists():
    print(f"❌ Data file not found: {data_file}")
    sys.exit(1)

df = pd.read_csv(data_file, index_col='date', parse_dates=True)
print(f"\n✅ Loaded {ticker}: {len(df)} candles")
print(f"Period: {df.index.min()} to {df.index.max()}")

# Rename columns
df = df.rename(columns={
    'open': 'Open', 'high': 'High', 'low': 'Low',
    'close': 'Close', 'volume': 'Volume'
})

print(f"Columns: {list(df.columns)}")

# Test ONE simple EMA strategy
print("\n" + "="*80)
print("TESTING EMA LONG STRATEGY (fast=10, slow=30, tp=0.04, ts=0.02)")
print("="*80)

strategy_config = {
    'strategy': 'ema_long',
    'fast': 10,
    'slow': 30,
    'tp': 0.04,
    'ts': 0.02
}

# Create engines
backtest_engine = BacktestEngineBT(config)
wf_validator = WalkForwardValidator(config)

print(f"\n📊 Backtest filters:")
print(f"  min_trades: {backtest_engine.min_trades}")
print(f"  min_sharpe: {backtest_engine.min_sharpe}")
print(f"  min_wr: {backtest_engine.min_wr}")

print(f"\n📊 Walk-Forward config:")
print(f"  train_days: {wf_validator.train_days}")
print(f"  test_days: {wf_validator.test_days}")
print(f"  n_periods: {wf_validator.n_periods}")

# Test single backtest (no walk-forward)
print(f"\n{'='*80}")
print("SINGLE BACKTEST (full data, no walk-forward)")
print("="*80)

result = backtest_engine.run(df, 'ema_long', strategy_config)

if result is None:
    print("❌ SINGLE BACKTEST FAILED - Returned None")
    print("Проверим почему...")
else:
    print("✅ SINGLE BACKTEST PASSED!")
    print(f"  Sharpe: {result['sharpe']:.3f}")
    print(f"  Return: {result['return']*100:.2f}%")
    print(f"  Win Rate: {result['win_rate']*100:.1f}%")
    print(f"  Trades: {result['total_trades']}")
    print(f"  Profit Factor: {result.get('profit_factor', 0):.2f}")
    print(f"  Stability: {result.get('stability', 0):.3f}")

# Test walk-forward
print(f"\n{'='*80}")
print("WALK-FORWARD VALIDATION")
print("="*80)

wf_result = wf_validator.run_walk_forward(df, 'ema_long', strategy_config, backtest_engine)

if wf_result is None:
    print("❌ WALK-FORWARD FAILED - Returned None")
else:
    print("✅ WALK-FORWARD PASSED!")
    print(f"  Aggregated Sharpe: {wf_result['sharpe']:.3f}")
    print(f"  Aggregated Return: {wf_result['return']*100:.2f}%")
    print(f"  Aggregated Win Rate: {wf_result['win_rate']*100:.1f}%")
    print(f"  Total Trades: {wf_result['total_trades']}")
    print(f"  Periods: {wf_result['n_periods']}")

# Test multiple parameters to find what works
print(f"\n{'='*80}")
print("TESTING MULTIPLE TP/SL COMBINATIONS")
print("="*80)

test_params = [
    (0.02, 0.01, "ultra short"),
    (0.03, 0.015, "short"),
    (0.04, 0.02, "medium"),
    (0.06, 0.03, "long"),
    (0.08, 0.04, "very long"),
]

for tp, ts, desc in test_params:
    config_test = {'strategy': 'ema_long', 'fast': 10, 'slow': 30, 'tp': tp, 'ts': ts}
    result = backtest_engine.run(df, 'ema_long', config_test)

    if result:
        print(f"✅ TP={tp*100:.1f}%, SL={ts*100:.1f}% ({desc}): Sharpe={result['sharpe']:.2f}, Return={result['return']*100:.1f}%, WR={result['win_rate']*100:.0f}%, Trades={result['total_trades']}")
    else:
        print(f"❌ TP={tp*100:.1f}%, SL={ts*100:.1f}% ({desc}): FAILED")

print(f"\n{'='*80}")
print("DIAGNOSIS COMPLETE")
print("="*80)
