#!/bin/bash
# Quick Status Check - по запросу

echo "================================================================================"
echo "STATUS CHECK - $(date '+%Y-%m-%d %H:%M:%S')"
echo "================================================================================"
echo ""

# Main processes
echo "📊 ПРОЦЕССЫ:"
main_pid=$(ps aux | grep "run_monitored" | grep -v grep | awk '{print $2}' | head -1)
if [ -n "$main_pid" ]; then
    echo "  Monitored PID: $main_pid"
    ps aux | grep "run_monitored" | grep -v grep | awk '{printf "  CPU: %s%%, MEM: %s%%, Time: %s\n", $3, $4, $10}'
else
    echo "  ❌ Monitored process NOT RUNNING!"
fi

parallel_pid=$(ps aux | grep "run_parallel" | grep -v grep | awk '{print $2}' | head -1)
if [ -n "$parallel_pid" ]; then
    echo "  Parallel PID: $parallel_pid"
    ps aux | grep "run_parallel" | grep -v grep | awk '{printf "  CPU: %s%%, MEM: %s%%, Time: %s\n", $3, $4, $10}'
else
    echo "  ❌ Parallel process NOT RUNNING!"
fi

echo ""
echo "Workers (8 expected):"
worker_count=$(ps aux | grep "spawn_main" | grep -v grep | wc -l | tr -d ' ')
echo "  Count: $worker_count"

if [ "$worker_count" -eq 8 ]; then
    echo "  ✅ All 8 workers active"

    # Check CPU usage
    avg_cpu=$(ps aux | grep "spawn_main" | grep -v grep | awk '{sum+=$3; count++} END {print sum/count}')
    echo "  Avg CPU: ${avg_cpu}%"

    # Check for stuck workers (CPU < 5%)
    stuck=$(ps aux | grep "spawn_main" | grep -v grep | awk -v avg="$avg_cpu" '$3 < 5.0 {print $2}')
    if [ -n "$stuck" ]; then
        echo "  ⚠️  WARNING: Some workers have low CPU!"
    fi
else
    echo "  ❌ Expected 8, got $worker_count"
fi

echo ""
echo "💾 CHECKPOINTS:"
python3 << 'PYEOF'
from pathlib import Path
from datetime import datetime

checkpoint_dir = Path("checkpoints")
if checkpoint_dir.exists():
    completed = list(checkpoint_dir.glob("*_checkpoint.json"))
    errors = list(checkpoint_dir.glob("*_error.json"))

    print(f"  Completed: {len(completed)}/97")
    print(f"  Failed: {len(errors)}")

    if completed:
        # Check latest
        completed.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        latest = completed[0]
        import time
        age_min = (time.time() - latest.stat().st_mtime) / 60

        if age_min < 60:
            print(f"  Latest: {age_min:.0f} min ago ✅")
        elif age_min < 120:
            print(f"  Latest: {age_min/60:.1f} hours ago")
        else:
            print(f"  Latest: {age_min/60:.1f} hours ago ⚠️")

        # Show last 5
        print(f"\n  Последние 5:")
        for i, cp in enumerate(completed[:5], 1):
            age = (time.time() - cp.stat().st_mtime) / 60
            print(f"    {i}. {cp.stem.replace('_checkpoint', '')} - {age:.0f} min ago")
else:
    print("  No checkpoint directory")
PYEOF

echo ""
echo "📈 ПРОГРЕСС:"
python3 << 'PYEOF'
from pathlib import Path
from datetime import datetime

checkpoint_dir = Path("checkpoints")
completed = len(list(checkpoint_dir.glob("*_checkpoint.json"))) if checkpoint_dir.exists() else 0

remaining = 97 - completed
progress_pct = (completed / 97) * 100

print(f"  Progress: {completed}/97 ({progress_pct:.1f}%)")
print(f"  Remaining: {remaining}")

# Estimate completion
if completed > 0:
    # Rough estimate: 15 hours per batch of 8
    batches_done = (completed + 7) // 8
    batches_total = 13  # (97 + 7) // 8
    batches_remaining = batches_total - batches_done
    hours_remaining = batches_remaining * 15

    print(f"  Est. remaining: ~{hours_remaining} hours")
else:
    print(f"  Est. remaining: ~194 hours (8.1 days)")
PYEOF

echo ""
echo "⏰  ВРЕМЯ ЗАПУСКА:"
ps aux | grep "run_monitored" | grep -v grep | awk '{print "  Started:", $9}'

echo ""
echo "================================================================================"
