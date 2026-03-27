#!/usr/bin/env python3
"""
QUALITY GUARD - Автономный мониторинг с приоритетом качества
============================================================
Следит за оптимизацией, перезапускает при проблемах
НЕ снижает параметры качества!
"""

import subprocess
import time
import logging
from datetime import datetime
import os
import psutil

# Критические параметры качества (НЕ ИЗМЕНЯТЬ!)
QUALITY_PARAMS = {
    'min_trades': 10,
    'min_sharpe': 0.8,
    'min_wr': 0.60
}

# Пороги для перезапуска
MAX_NO_ACTIVITY_MIN = 10  # минут без активности лога
MIN_CPU_THRESHOLD = 10    # минимальный суммарный CPU %
MIN_WORKERS = 8          # минимальное количество воркеров


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler('quality_guard.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def check_workers(logger):
    """Проверить что воркеры живы и работают"""
    try:
        result = subprocess.run(
            ['ps', 'aux'],
            capture_output=True,
            text=True
        )

        # Считаем воркеры
        workers = [line for line in result.stdout.split('\n') if 'run_SBER_8cores_fork' in line and 'grep' not in line]
        worker_count = len(workers) - 1  # minus main process

        # Считаем общий CPU
        total_cpu = 0
        for line in workers:
            if 'run_SBER_8cores_fork' in line:
                try:
                    cpu = float(line.split()[2])
                    total_cpu += cpu
                except:
                    pass

        if worker_count < MIN_WORKERS:
            logger.error(f"CRITICAL: Only {worker_count} workers (expected {MIN_WORKERS})")
            return False

        if total_cpu < MIN_CPU_THRESHOLD:
            logger.warning(f"Low CPU: {total_cpu:.1f}% (threshold: {MIN_CPU_THRESHOLD}%)")

        logger.info(f"Workers: {worker_count}, CPU: {total_cpu:.1f}% - OK")
        return True

    except Exception as e:
        logger.error(f"Error checking workers: {e}")
        return False


def check_log_activity(logger):
    """Проверить что лог обновляется"""
    try:
        if not os.path.exists('sber_8cores.log'):
            logger.error("Log file not found!")
            return False

        mtime = os.path.getmtime('sber_8cores.log')
        age_seconds = time.time() - mtime
        age_min = age_seconds / 60

        if age_min > MAX_NO_ACTIVITY_MIN:
            logger.error(f"Log not updated for {age_min:.1f} minutes (threshold: {MAX_NO_ACTIVITY_MIN})")
            return False

        # Получить последний прогресс
        result = subprocess.run(
            "grep 'Tested:' sber_8cores.log | tail -1",
            shell=True,
            capture_output=True,
            text=True
        )

        if result.returncode == 0 and result.stdout.strip():
            logger.info(f"Log OK: {result.stdout.strip()}")
        else:
            logger.warning("No progress entries in log")

        return True

    except Exception as e:
        logger.error(f"Error checking log: {e}")
        return False


def check_progress(logger):
    """Проверить прогресс и обнаружить зависания"""
    try:
        # Получить последние записи о прогрессе
        result = subprocess.run(
            "grep 'Tested:' sber_8cores.log | tail -20",
            shell=True,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            return True

        lines = result.stdout.strip().split('\n') if result.stdout.strip() else []

        if len(lines) < 5:
            return True

        # Проверить что прогресс идет
        # Если последние 20 записей с одинаковым tested - зависло
        tested_values = []
        for line in lines:
            try:
                parts = line.split('Tested: ')[1].split('/')[0]
                tested_values.append(int(parts))
            except:
                pass

        if len(tested_values) >= 10:
            if len(set(tested_values[-10:])) == 1:
                logger.error(f"Stuck detected: same tested value for last 10 entries: {tested_values[-1]}")
                return False

        logger.info(f"Progress: {tested_values[-1] if tested_values else 'N/A'} tested - OK")
        return True

    except Exception as e:
        logger.error(f"Error checking progress: {e}")
        return True


def verify_config_quality(logger):
    """Проверить что конфиг не был изменен в худшую сторону"""
    try:
        result = subprocess.run(
            "grep -A 10 'filters:' config_test_one_ticker.yaml | grep -E 'min_trades|min_sharpe|min_wr'",
            shell=True,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            logger.warning("Could not verify config")
            return True

        config_text = result.stdout

        # Проверяем каждый параметр
        all_ok = True
        for param, expected_value in QUALITY_PARAMS.items():
            if param in config_text:
                try:
                    # Извлечь значение из конфига
                    value_line = [l for l in config_text.split('\n') if param in l][0]
                    actual_value = float(value_line.split(':')[1].strip())

                    if actual_value < expected_value:
                        logger.error(f"QUALITY VIOLATION: {param} = {actual_value} < {expected_value}")
                        all_ok = False
                    else:
                        logger.debug(f"{param}: {actual_value} ✓")
                except Exception as e:
                    logger.warning(f"Could not verify {param}: {e}")

        if all_ok:
            logger.info("Quality parameters OK ✓")

        return all_ok

    except Exception as e:
        logger.error(f"Error verifying config: {e}")
        return True


def restart_optimization(logger):
    """Перезапустить оптимизацию"""
    logger.info("="*60)
    logger.info("ATTEMPTING RESTART...")
    logger.info("="*60)

    try:
        # Убить все процессы
        logger.info("Killing existing processes...")
        subprocess.run(['pkill', '-9', '-f', 'run_SBER_8cores'], timeout=10)

        time.sleep(5)

        # Перезапустить
        logger.info("Starting optimization...")
        cmd = "nohup python3 run_SBER_8cores_fork.py > sber_8cores_restart.log 2>&1 & echo $!"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        pid = result.stdout.strip()
        logger.info(f"Restarted with PID: {pid}")

        return True

    except Exception as e:
        logger.error(f"Failed to restart: {e}")
        return False


def main():
    logger = setup_logging()

    logger.info("="*60)
    logger.info("QUALITY GUARD - Автономный мониторинг")
    logger.info("="*60)
    logger.info(f"Quality parameters: {QUALITY_PARAMS}")
    logger.info(f"Check interval: 60 seconds")
    logger.info("")

    check_count = 0

    while True:
        check_count += 1

        try:
            logger.info(f"\n[Check {check_count}] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

            # Проверки
            workers_ok = check_workers(logger)
            log_ok = check_log_activity(logger)
            progress_ok = check_progress(logger)
            config_ok = verify_config_quality(logger)

            # Если все плохо - перезапуск
            if not workers_ok or not log_ok or not progress_ok:
                logger.warning("Issues detected, attempting restart...")
                restart_optimization(logger)
            elif not config_ok:
                logger.error("CONFIG QUALITY VIOLATION! Manual intervention required!")
                logger.error("DO NOT RESTART - fix config first!")
                break

            # Ждем перед следующей проверкой
            logger.info("Check complete, waiting 60 seconds...")
            time.sleep(60)

        except KeyboardInterrupt:
            logger.info("\nMonitoring stopped by user")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            time.sleep(60)


if __name__ == '__main__':
    main()
