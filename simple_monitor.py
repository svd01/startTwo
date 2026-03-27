#!/usr/bin/env python3
"""
SIMPLE MONITOR - Простая проверка что тикеры живы
"""

import subprocess
import time
import logging
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('simple_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def check_and_restart():
    """Проверить и перезапустить умершие тикеры"""
    # Тикеры для мониторинга
    priority_tickers = ['SBER', 'GAZP', 'ROSN', 'NVTK', 'LKOH', 'VTBR',
                       'TATN', 'PLZL', 'SIBN', 'GMKN', 'MGNT', 'MTSS']

    running = []
    dead = []

    # Проверить SBER отдельно (auto_monitor)
    try:
        with open('auto_monitor.log', 'r') as f:
            content = f.read()
            if 'Progress:' in content[-1000:]:
                running.append('SBER')
    except:
        dead.append('SBER')

    # Проверить остальные тикеры
    for ticker in priority_tickers[1:]:  # Skip SBER
        log_file = f'{ticker.lower()}_2workers.log'

        if Path(log_file).exists():
            # Проверить модификация
            mtime = Path(log_file).stat().st_mtime
            age = time.time() - mtime

            # Если лог обновлялся за последние 2 минуты - жив
            if age < 120:
                running.append(ticker)
            else:
                dead.append(ticker)
        else:
            dead.append(ticker)

    logger.info(f"✅ Running: {running}")
    logger.info(f"❌ Dead: {dead}")

    # Перезапустить умершие (максимум 5 одновременно)
    slots = 5 - len(running)
    if slots > 0 and dead:
        launched = 0
        for ticker in dead:
            if launched >= slots:
                break

            # Проверить данные
            if not Path(f'data/historical/{ticker}.csv').exists():
                logger.warning(f"⚠️  No data for {ticker}, skipping")
                continue

            try:
                logger.info(f"🚀 Restarting {ticker}...")
                subprocess.Popen(
                    ['nohup', 'python3', 'run_ticker_2workers.py', ticker],
                    stdout=open(f'{ticker.lower()}_restart.log', 'w'),
                    stderr=subprocess.STDOUT
                )
                running.append(ticker)
                launched += 1
                logger.info(f"✅ {ticker} restarted")
            except Exception as e:
                logger.error(f"❌ Failed to restart {ticker}: {e}")

    return running


def show_progress(running):
    """Показать прогресс"""
    logger.info("\n📊 Progress:")

    for ticker in running:
        try:
            if ticker == 'SBER':
                with open('auto_monitor.log', 'r') as f:
                    lines = f.readlines()
                progress_lines = [l for l in lines if 'Tested:' in l]
                if progress_lines:
                    logger.info(f"  {ticker}: {progress_lines[-1].strip()}")
            else:
                log_file = f'{ticker.lower()}_2workers.log'
                with open(log_file, 'r') as f:
                    lines = f.readlines()
                tested_lines = [l for l in lines if 'Tested:' in l]
                if tested_lines:
                    logger.info(f"  {ticker}: {tested_lines[-1].strip()}")
        except:
            logger.info(f"  {ticker}: checking...")


def main():
    """Главный цикл"""
    logger.info("="*80)
    logger.info("SIMPLE MONITOR - Auto-check every 5 minutes")
    logger.info("="*80)

    while True:
        logger.info(f"\n{'='*80}")
        logger.info(f"Check: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"{'='*80}")

        running = check_and_restart()
        show_progress(running)

        logger.info(f"\n✅ Active: {len(running)} tickers")
        logger.info("⏳  Waiting 300 seconds...")

        time.sleep(300)


if __name__ == '__main__':
    main()
