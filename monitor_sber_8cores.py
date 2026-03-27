#!/usr/bin/env python3
"""
MONITORING SBER 8-CORES OPTIMIZATION
====================================
"""

import subprocess
import time
import psutil
from datetime import datetime, timedelta

print("="*80)
print("МОНИТОРИНГ SBER ОПТИМИЗАЦИИ - 8 ЯДЕР")
print("="*80)

# PID основного процесса
try:
    result = subprocess.run(['pgrep', '-f', 'run_SBER_8cores_fork'],
                          capture_output=True, text=True)
    main_pid = result.stdout.strip().split('\n')[0]
    main_pid = int(main_pid)
except:
    print("❌ Процесс не найден")
    exit(1)

print(f"Main PID: {main_pid}")

# Проверка workers
print("\nПроверка workers...")
workers = []
for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
    try:
        if 'run_SBER_8cores_fork' in proc.info['name']:
            workers.append(proc.info)
    except:
        pass

print(f"Workers: {len(workers)} процессов")
for w in workers[:8]:
    print(f"  PID {w['pid']}: {w['cpu_percent']:.1f}% CPU")

# Общий CPU
total_cpu = sum(w['cpu_percent'] for w in workers[:8])
print(f"\nОбщая нагрузка: {total_cpu:.1f}% ({total_cpu/100:.1f} ядер)")

# Лог
print(f"\nПоследние 20 строк лога:")
print("-"*40)
try:
    with open('sber_8cores.log', 'r') as f:
        lines = f.readlines()
        for line in lines[-20:]:
            print(line.rstrip())
except FileNotFoundError:
    print("Лог файл не найден")

print("\n"+"="*80)
print("МОНИТОРИНГ ЗАПУЩЕН")
print("="*80)
print(f"Команда для отслеживания:")
print(f"  tail -f sber_8cores.log | grep -E 'Worker|Tested|Chunk|completed'")
print()
