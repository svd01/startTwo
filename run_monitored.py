#!/usr/bin/env python3
"""
Monitored Runner - авто-перезапуск если падают воркеры
====================================================
"""

import sys
import os
import time
import signal
import subprocess
from pathlib import Path
from datetime import datetime
import logging

# Add to path
sys.path.insert(0, str(Path(__file__).parent))


def setup_logging():
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = log_dir / f"monitored_{timestamp}.log"

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )

    return logging.getLogger(__name__)


def check_workers_alive(main_pid: int) -> bool:
    """Проверить что 8 воркеров активны и не зависли"""
    try:
        result = subprocess.run(
            ['ps', 'aux'],
            capture_output=True,
            text=True
        )

        # Count worker processes (spawn_main)
        worker_count = result.stdout.count('spawn_main')

        if worker_count < 8:
            return False

        # Check CPU usage - если 0% значит зависли
        for line in result.stdout.split('\n'):
            if 'spawn_main' in line:
                parts = line.split()
                if len(parts) >= 3:
                    cpu = float(parts[2])
                    # Если CPU < 1% для воркера - возможно завис
                    if cpu < 1.0:
                        return False

        return True
    except:
        return False


def check_progress_stuck(logger) -> bool:
    """Проверить что прогресс не застрял"""
    try:
        from pathlib import Path
        checkpoint_dir = Path('checkpoints')
        if not checkpoint_dir.exists():
            return False

        # Check latest checkpoint
        checkpoints = list(checkpoint_dir.glob('*_checkpoint.json'))
        if not checkpoints:
            return False  # Еще нет результатов - норм

        # Sort by modification time
        checkpoints.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        latest = checkpoints[0]

        # If latest checkpoint is older than 2 hours - stuck
        import time
        age = time.time() - latest.stat().st_mtime
        if age > 7200:  # 2 hours
            logger.warning(f"Latest checkpoint {latest.name} is {age/60:.0f} min old - might be stuck")
            return True

        return False
    except:
        return False


def check_log_activity(log_file: Path) -> bool:
    """Проверить что логи пишутся"""
    try:
        if not log_file.exists():
            return False

        # Check last modification
        import time
        age = time.time() - log_file.stat().st_mtime

        # If log not updated in 30 min - stuck
        if age > 1800:
            return False

        return True
    except:
        return False


def send_status_report(logger, elapsed_hours, completed, remaining, eta_hours):
    """Отправить статус отчет"""
    report = f"""
================================================================================
STATUS REPORT - {datetime.now().strftime('%Y-%m-%d %H:%M')}
================================================================================
Runtime: {elapsed_hours:.1f} hours
Progress: {completed} completed, {remaining} remaining
ETA: {eta_hours:.1f} hours
Workers: 8 cores running
================================================================================
"""
    logger.info(report)
    return report


def main():
    logger = setup_logging()

    logger.info("="*80)
    logger.info("STARTWO MONITORED RUN - AUTO RESTART")
    logger.info("="*80)

    # Start parallel run
    process = None
    restart_count = 0
    max_restarts = 10

    start_time = datetime.now()
    last_status_time = start_time

    try:
        while restart_count < max_restarts:
            if process is None or process.poll() is not None:
                # Start new process
                if process is not None:
                    restart_count += 1
                    logger.warning(f"Process died, restarting #{restart_count}/{max_restarts}")

                logger.info("Starting parallel run...")
                process = subprocess.Popen(
                    ['python3', 'run_parallel.py'],
                    cwd='/Users/svd/startTwo'
                )

                logger.info(f"Started PID: {process.pid}")

            # Check workers every 30 seconds
            time.sleep(30)

            # Workers alive?
            if not check_workers_alive(process.pid):
                logger.error("Workers died or stuck! Killing and restarting...")
                process.kill()
                time.sleep(5)
                continue

            # Check if progress stuck
            if check_progress_stuck(logger):
                logger.error("Progress stuck! Killing and restarting...")
                process.kill()
                time.sleep(5)
                continue

            # Check log activity
            log_dir = Path('logs')
            log_files = list(log_dir.glob('parallel_run_*.log'))
            if log_files:
                latest_log = max(log_files, key=lambda p: p.stat().st_mtime)
                if not check_log_activity(latest_log):
                    logger.error(f"Log {latest_log.name} not updating! Process might be stuck...")
                    # Don't restart yet, might be just slow
                    # But mark it
                    if (datetime.now() - last_status_time).total_seconds() > 3600:  # 1 hour
                        logger.error("Log stuck for 1 hour! Restarting...")
                        process.kill()
                        time.sleep(5)
                        continue

            # Status every 5 hours
            elapsed = (datetime.now() - last_status_time).total_seconds()
            if elapsed >= 5 * 60 * 60:  # 5 hours
                # Check progress
                checkpoint_dir = Path('checkpoints')
                completed = len(list(checkpoint_dir.glob('*_checkpoint.json')))

                total_tickers = 97  # All tickers
                remaining = total_tickers - completed

                elapsed_total = (datetime.now() - start_time).total_seconds() / 3600
                avg_hours_per_ticker = elapsed_total / completed if completed > 0 else 0
                eta_hours = avg_hours_per_ticker * remaining if completed > 0 else 0

                send_status_report(logger, elapsed_total, completed, remaining, eta_hours)
                last_status_time = datetime.now()

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        if process:
            process.terminate()

    logger.info("="*80)
    logger.info(f"MONITORED RUN ENDED - Restarts: {restart_count}")
    logger.info("="*80)


if __name__ == "__main__":
    main()
