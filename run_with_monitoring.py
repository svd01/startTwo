#!/usr/bin/env python3
"""
Autonomous Runner с мониторингом статуса
========================================

Запускает оптимизацию, следит за процессами,
отправляет статусы каждые 20 минут
"""

import subprocess
import time
import yaml
import logging
from pathlib import Path
from datetime import datetime, timedelta
import psutil
import os
import signal


class StatusMonitor:
    """Монитор статуса"""

    def __init__(self):
        self.log_dir = Path("logs")
        self.checkpoint_dir = Path("checkpoints")
        self.process = None
        self.last_status = None

    def check_process_alive(self) -> bool:
        """Проверить жив ли процесс"""
        if self.process is None:
            return False

        return self.process.poll() is None

    def get_progress(self) -> dict:
        """Получить прогресс из checkpoint"""
        if not self.checkpoint_dir.exists():
            return {'completed': 0, 'remaining': 0}

        # Count checkpoints
        completed = len(list(self.checkpoint_dir.glob("*_checkpoint.json")))
        failed = len(list(self.checkpoint_dir.glob("*_error.json")))

        return {
            'completed': completed,
            'failed': failed,
            'total_processed': completed + failed
        }

    def get_latest_log_lines(self, n: int = 20) -> list:
        """Получить последние n строк из лога"""
        log_files = sorted(self.log_dir.glob("optimization_*.log"), reverse=True)

        if not log_files:
            return []

        latest_log = log_files[0]

        try:
            with open(latest_log, 'r') as f:
                lines = f.readlines()
                return lines[-n:]
        except:
            return []

    def send_status(self):
        """Отправить статус"""
        progress = self.get_progress()
        log_lines = self.get_latest_log_lines(10)

        status = {
            'timestamp': datetime.now().isoformat(),
            'process_alive': self.check_process_alive(),
            'progress': progress,
            'recent_logs': ''.join(log_lines[-5:]),
            'cpu_usage': psutil.cpu_percent(interval=1),
            'memory_usage': psutil.virtual_memory().percent
        }

        # Print status
        print("\n" + "="*80)
        print(f" STATUS REPORT - {status['timestamp']}")
        print("="*80)
        print(f"Process: {'🟢 RUNNING' if status['process_alive'] else '🔴 STOPPED'}")
        print(f"Progress: {progress['completed']} completed, {progress['failed']} failed")
        print(f"CPU: {status['cpu_usage']:.1f}% | Memory: {status['memory_usage']:.1f}%")
        print(f"\nRecent logs:")
        print(status['recent_logs'])
        print("="*80 + "\n")

        self.last_status = status

        return status


def run_with_monitoring(config_file: str = "config.yaml"):
    """Запустить оптимизацию с мониторингом"""

    # Setup logging
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    # Start optimization process
    print("🚀 Starting StartTwo optimization...")

    process = subprocess.Popen(
        ['python3', 'optimization_system/main.py'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=Path.cwd()
    )

    monitor = StatusMonitor()
    monitor.process = process

    # Status interval (20 minutes)
    status_interval = 20 * 60  # 20 minutes in seconds
    last_status_time = time.time()

    # First status after 5 minutes
    first_status = 5 * 60

    print(f"✅ Process started with PID: {process.pid}")
    print(f"📊 First status in 5 minutes, then every 20 minutes")

    try:
        while True:
            # Check if process is still alive
            if not monitor.check_process_alive():
                print(f"\n🏁 Process finished with code: {process.poll()}")
                break

            current_time = time.time()
            time_elapsed = current_time - last_status_time

            # Send status
            if current_time - last_status_time >= status_interval:
                monitor.send_status()
                last_status_time = current_time

            # First status after 5 minutes
            elif time_elapsed < first_status:
                # Check if 5 minutes passed
                if time_elapsed >= first_status:
                    monitor.send_status()
                    last_status_time = current_time

            # Sleep a bit
            time.sleep(60)

    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
        print(f"📊 Sending final status...")

        monitor.send_status()

        # Ask user
        response = input("\nKill process? (y/n): ")

        if response.lower() == 'y':
            print("🛑 Terminating process...")
            process.terminate()

            try:
                process.wait(timeout=10)
                print("✅ Process terminated")
            except subprocess.TimeoutExpired:
                print("⚠️  Force killing...")
                process.kill()
                process.wait()
                print("✅ Process killed")

    return monitor


if __name__ == "__main__":
    monitor = run_with_monitoring()

    print("\n" + "="*80)
    print("FINAL STATUS")
    print("="*80)
    monitor.send_status()
