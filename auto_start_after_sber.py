#!/usr/bin/env python3
"""
AUTO STARTER - Запуск пакетной обработки после SBER
==================================================
Мониторит SBER оптимизацию и автоматически запускает
обработку 100 тикеров после завершения.
"""

import subprocess
import time
import logging
from datetime import datetime
import os


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler('auto_starter.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def check_sber_running():
    """Проверить что SBER оптимизация запущена"""
    result = subprocess.run(
        ['ps', 'aux'],
        capture_output=True,
        text=True
    )
    return 'run_SBER_8cores' in result.stdout


def check_sber_progress():
    """Проверить прогресс SBER"""
    if not os.path.exists('sber_8cores.log'):
        return None

    # Get last progress line
    result = subprocess.run(
        "grep -E 'Tested:|Completed|FINAL' sber_8cores.log | tail -5",
        shell=True,
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        return result.stdout.strip()
    return None


def start_batch_processing(logger):
    """Запустить пакетную обработку 100 тикеров"""
    logger.info("="*80)
    logger.info("SBER COMPLETED - STARTING BATCH PROCESSING OF 100 TICKERS")
    logger.info("="*80)

    cmd = "nohup python3 run_batch_100_tickers.py > batch_processing.log 2>&1 & echo $!"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

    pid = result.stdout.strip()
    logger.info(f"Batch processing started with PID: {pid}")

    # Save PID
    with open('batch_processing_pid.txt', 'w') as f:
        f.write(pid)

    return pid


def main():
    logger = setup_logging()

    logger.info("="*80)
    logger.info("AUTO STARTER - Monitoring SBER optimization")
    logger.info("="*80)

    check_interval = 300  # 5 минут
    no_activity_threshold = 900  # 15 минут без активности = завершено

    last_log_time = None
    if os.path.exists('sber_8cores.log'):
        last_log_time = os.path.getmtime('sber_8cores.log')

    while True:
        # Check if SBER still running
        if not check_sber_running():
            logger.info("SBER process not found - checking if completed...")
            progress = check_sber_progress()
            logger.info(f"Last SBER progress: {progress}")

            # Check for completion markers
            result = subprocess.run(
                "grep -E 'FINAL RESULTS|Total time|Results saved' sber_8cores.log | tail -3",
                shell=True,
                capture_output=True,
                text=True
            )

            if result.returncode == 0 and result.stdout.strip():
                logger.info("SBER appears completed!")
                logger.info(f"Completion markers: {result.stdout.strip()}")

                # Start batch processing
                start_batch_processing(logger)
                break
            else:
                logger.warning("SBER process died without completion markers")
                # Still start batch processing - user can decide
                time.sleep(60)
                continue

        # Check log file activity
        if os.path.exists('sber_8cores.log'):
            current_log_time = os.path.getmtime('sber_8cores.log')
            time_since_update = time.time() - current_log_time

            # Get current progress
            progress = check_sber_progress()

            if progress:
                logger.info(f"SBER running - {progress}")
                last_log_time = current_log_time
            elif time_since_update > no_activity_threshold:
                logger.warning(f"No SBER activity for {time_since_update/60:.1f} minutes")
                logger.info("Assuming SBER completed or stuck - starting batch processing")
                start_batch_processing(logger)
                break

        # Wait before next check
        logger.debug(f"Waiting {check_interval}s until next check...")
        time.sleep(check_interval)

    logger.info("Auto starter completed - batch processing is now running")


if __name__ == '__main__':
    main()
