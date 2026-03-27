#!/usr/bin/env python3
"""
AUTO MONITOR - Автономный мониторинг с авто-перезапуском
==========================================================
Запускает SBER оптимизацию и перезапускает при падении
"""

import subprocess
import time
import logging
from datetime import datetime
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('auto_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def run_optimization():
    """Запустить оптимизацию"""
    logger.info("="*60)
    logger.info("STARTING OPTIMIZATION")
    logger.info("="*60)

    cmd = ["python3", "run_SBER_8cores_fork.py"]
    log_file = open(f'sber_auto_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', 'w')

    process = subprocess.Popen(
        cmd,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        cwd='/Users/svd/startTwo'
    )

    return process, log_file

def check_progress(log_path):
    """Проверить прогресс в логе"""
    try:
        with open(log_path, 'r') as f:
            lines = f.readlines()

        # Найти последние записи Tested
        tested_lines = [l for l in lines if 'Tested:' in l]
        if tested_lines:
            return tested_lines[-1].strip()
        return None
    except:
        return None

def main():
    logger.info("AUTO MONITOR - Started")
    logger.info("Will auto-restart on crash")

    restart_count = 0
    max_restarts = 500

    while restart_count < max_restarts:
        try:
            # Запустить
            process, log_file = run_optimization()
            log_path = log_file.name

            logger.info(f"Started with PID: {process.pid}")
            logger.info(f"Log: {log_path}")

            # Мониторинг
            while True:
                # Проверить если процесс умер
                result = process.poll()
                if result is not None:
                    logger.error(f"Process died with code: {result}")
                    break

                # Каждую минуту проверить прогресс
                time.sleep(60)

                progress = check_progress(log_path)
                if progress:
                    logger.info(f"Progress: {progress}")

            # Закрыть лог
            log_file.close()

            # Перезапуск
            restart_count += 1
            logger.warning(f"Restarting... (attempt {restart_count}/{max_restarts})")
            time.sleep(10)

        except KeyboardInterrupt:
            logger.info("Stopped by user")
            break
        except Exception as e:
            logger.error(f"Error: {e}", exc_info=True)
            time.sleep(30)

    logger.info("AUTO MONITOR - Stopped")

if __name__ == '__main__':
    main()
