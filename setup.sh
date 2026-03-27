#!/bin/bash
# Quick Start Script for StartTwo

echo "🚀 StartTwo - Quick Start"
echo "========================"
echo ""

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p optimization_system/{core,indicators,filters,scoring,results}
mkdir -p optimization_system/results/{raw,processed,top/{by_ticker,by_strategy,by_regime},summary,portfolios}
mkdir -p data logs checkpoints

# Create symbolic link
if [ ! -d "data/historical" ]; then
    echo "🔗 Creating symbolic link to historical data..."
    ln -s /Users/svd/startOne/data/historical data/historical
fi

# Create tickers list
echo "📝 Creating tickers list..."
python3 << 'EOF'
import pandas as pd
from pathlib import Path

data_dir = Path("/Users/svd/startOne/data/historical")
df_tickers = pd.read_csv('/Users/svd/startOne/100tbank.csv')

good_tickers = []
for ticker in df_tickers['ticker']:
    csv_path = data_dir / f'{ticker}.csv'
    if csv_path.exists():
        df = pd.read_csv(csv_path)
        df['date'] = pd.to_datetime(df['date'])
        df_24_25 = df[(df['date'] >= '2024-01-01') & (df['date'] <= '2025-12-31')]
        if len(df_24_25) >= 200:
            good_tickers.append(ticker)

df_good = df_tickers[df_tickers['ticker'].isin(good_tickers)]
df_good.to_csv('tickers_2024_2025.csv', index=False)
print(f"✅ Created tickers_2024_2025.csv with {len(df_good)} tickers")
EOF

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Test run (1 ticker, ~5-10 min):"
echo "   python3 test_run.py"
echo ""
echo "2. Full run (96 tickers, ~12-20 hours):"
echo "   python3 run_with_monitoring.py"
echo ""
echo "📊 Status will be reported every 20 minutes"
echo ""
