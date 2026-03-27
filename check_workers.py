#!/usr/bin/env python3
"""
Мониторинг workers - проверка every 5 минут
============================================
"""

import subprocess
import time
import logging
from pathlib import Path
from datetime import datetime, timedelta

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('logs/monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def check_workers_alive() -> dict:
    """Проверить что 8 workers активны"""
    try:
        result = subprocess.run(
            ['ps', 'aux'],
            capture_output=True,
            text=True
        )

        lines = result.stdout.split('\n')

        # Find main process PID
        main_pid = None
        for line in lines:
            if 'run_parallel_fixed.py' in line and 'defunct' not in line:
                parts = line.split()
                if len(parts) >= 2:
                    main_pid = parts[1]
                    break

        if main_pid is None:
            return {'workers': 0, 'main': 0, 'ok': False}

        # Count workers that are children of main process
        worker_count = 0
        for line in lines:
            if 'spawn_main' in line and main_pid in line:
                worker_count += 1

        # Also check if main process is running
        main_running = any(f'run_parallel_fixed.py' in line and 'defunct' not in line for line in lines)

        return {
            'workers': worker_count,
            'main': 1 if main_running else 0,
            'main_pid': main_pid,
            'ok': main_running  # Just check main is running, workers can vary
        }
    except Exception as e:
        logger.error(f"Error checking workers: {e}")
        return {'workers': 0, 'main': 0, 'ok': False}


def check_log_activity() -> bool:
    """Проверить что логи обновляются"""
    try:
        log_files = list(Path('logs').glob('parallel_fixed_output.log'))
        if not log_files:
            return False

        latest_log = max(log_files, key=lambda p: p.stat().st_mtime)
        age = time.time() - latest_log.stat().st_mtime

        # Лог должен обновляться каждые 5 минут
        return age < 300
    except:
        return False


def check_progress() -> dict:
    """Проверить что есть прогресс"""
    try:
        log_file = Path('logs/parallel_fixed_output.log')
        if not log_file.exists():
            return {'ok': False, 'reason': 'no log'}

        # Get last 50 lines
        result = subprocess.run(
            ['tail', '-50', str(log_file)],
            capture_output=True,
            text=True
        )

        lines = result.stdout.split('\n')

        # Check for recent activity
        tested_lines = [l for l in lines if 'Tested:' in l]
        progress_lines = [l for l in lines if 'Progress:' in l]

        return {
            'ok': len(tested_lines) > 0 or len(progress_lines) > 0,
            'tested_count': len(tested_lines),
            'progress_count': len(progress_lines)
        }
    except Exception as e:
        return {'ok': False, 'reason': str(e)}


def restart_parallel():
    """Перезапустить parallel run"""
    logger.warning("Attempting to restart parallel run...")

    # Kill old processes
    subprocess.run(['pkill', '-9', '-f', 'run_parallel_fixed.py'], capture_output=True)
    time.sleep(5)

    # Start new
    subprocess.Popen(
        ['nohup', 'python3', 'run_parallel_fixed.py'],
        stdout=open('logs/parallel_fixed_output.log', 'a'),
        stderr=subprocess.STDOUT,
        cwd='/Users/svd/startTwo'
    )

    logger.info("Parallel run restarted")


def send_status():
    """Отправить статус"""
    try:
        # Get progress
        result = subprocess.run(
            ['grep', 'Progress:', 'logs/parallel_fixed_output.log'],
            capture_output=True,
            text=True
        )

        lines = result.stdout.strip().split('\n')
        if lines:
            latest = lines[-1]
            logger.info(f"Latest progress: {latest}")
    except:
        pass


def main():
    logger.info("="*80)
    logger.info("MONITORING STARTED")
    logger.info("="*80)

    check_interval = 300  # 5 minutes
    check_count = 0
    max_checks = 1000  # Run for a long time

    while check_count < max_checks:
        check_count += 1

        logger.info(f"\n--- Check #{check_count} at {datetime.now().strftime('%H:%M:%S')} ---")

        # Check workers
        workers_status = check_workers_alive()
        logger.info(f"Workers: {workers_status['workers']}/8, Main: {workers_status['main']}, OK: {workers_status['ok']}")

        # Check log activity
        log_ok = check_log_activity()
        logger.info(f"Log activity: {'OK' if log_ok else 'STALE'}")

        # Check progress
        progress = check_progress()
        logger.info(f"Progress: OK={progress['ok']}, Tested lines={progress.get('tested_count', 0)}, Progress lines={progress.get('progress_count', 0)}")

        # All checks passed?
        all_ok = workers_status['ok'] and log_ok and progress['ok']

        if not all_ok:
            logger.error("CHECKS FAILED!")
            if not workers_status['ok']:
                logger.error(f"Workers died! Expected 8, got {workers_status['workers']}")
            if not log_ok:
                logger.error("Log not updating!")
            if not progress['ok']:
                logger.error(f"No progress! Reason: {progress.get('reason', 'unknown')}")

            # Restart
            restart_parallel()
            logger.info("Waiting 5 minutes after restart...")
            time.sleep(300)
            continue

        # Send status every 30 minutes
        if check_count % 6 == 0:
            send_status()

        # Wait for next check
        logger.info(f"Waiting {check_interval//60} minutes until next check...")
        time.sleep(check_interval)

    logger.info("="*80)
    logger.info("MONITORING ENDED")
    logger.info("="*80)


if __name__ == "__main__":
    main()
