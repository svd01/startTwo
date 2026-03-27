#!/usr/bin/env python3
"""
AUTO TICKER MANAGER - Автономный менеджер 100 тикеров
====================================================
Запускает оптимизацию тикеров по очереди, контролирует качество
"""

import subprocess
import time
import logging
import pandas as pd
from pathlib import Path
from datetime import datetime
import psutil
import os

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('auto_ticker_manager.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def get_available_tickers():
    """Получить список доступных тикеров с данными"""
    try:
        df = pd.read_csv('100tbank.csv')
        tickers = df['ticker'].tolist()

        # Проверить наличие данных
        available = []
        for ticker in tickers:
            if Path(f'data/historical/{ticker}.csv').exists():
                available.append(ticker)

        return available
    except Exception as e:
        logger.error(f"Error reading tickers: {e}")
        return []


def get_completed_tickers():
    """Получить список завершенных тикеров"""
    results_dir = Path('results_test')
    completed = []

    if results_dir.exists():
        for file in results_dir.glob('*_2workers_results.json'):
            ticker = file.stem.split('_')[0].upper()
            completed.append(ticker)

    return completed


def get_running_tickers():
    """Получить список запущенных тикеров"""
    running = []

    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info['cmdline']
            if cmdline and 'run_ticker_2workers.py' in ' '.join(cmdline):
                # Найти тикер в командной строке
                for arg in cmdline:
                    if arg.isalpha() and len(arg) <= 5 and arg.isupper():
                        running.append(arg)
                        break
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    return list(set(running))


def launch_ticker(ticker):
    """Запустить оптимизацию тикера"""
    logger.info(f"🚀 Launching {ticker}...")

    log_file = f'{ticker.lower()}_run.log'
    pid_file = f'{ticker.lower()}.pid'

    try:
        # Запустить процесс
        process = subprocess.Popen(
            ['python3', 'run_ticker_2workers.py', ticker],
            stdout=open(log_file, 'w'),
            stderr=subprocess.STDOUT,
            cwd='/Users/svd/startTwo'
        )

        # Сохранить PID
        with open(pid_file, 'w') as f:
            f.write(str(process.pid))

        logger.info(f"✅ {ticker} started with PID {process.pid}")
        return process.pid

    except Exception as e:
        logger.error(f"❌ Failed to launch {ticker}: {e}")
        return None


def check_ticker_alive(ticker):
    """Проверить что тикер жив"""
    pid_file = f'{ticker.lower()}.pid'

    if not Path(pid_file).exists():
        return False

    try:
        with open(pid_file, 'r') as f:
            pid = int(f.read().strip())

        return psutil.pid_exists(pid)
    except:
        return False


def cleanup_ticker(ticker):
    """Очистить файлы тикера"""
    pid_file = f'{ticker.lower()}.pid'

    try:
        if Path(pid_file).exists():
            os.remove(pid_file)
    except:
        pass


def get_ticker_progress(ticker):
    """Получить прогресс тикера из лога"""
    log_file = f'{ticker.lower()}_2workers.log'

    if not Path(log_file).exists():
        return None

    try:
        with open(log_file, 'r') as f:
            lines = f.readlines()

        # Найти последние записи Tested
        tested_lines = [l for l in lines if 'Tested:' in l]

        if not tested_lines:
            return None

        # Парсить последнюю строку
        last_line = tested_lines[-1]
        # Формат: Tested: 1000/594743, Passed: 0

        parts = last_line.split('Tested: ')[1].split(',')
        tested = parts[0].split('/')[0].strip()

        return int(tested) if tested.isdigit() else 0

    except Exception as e:
        logger.warning(f"Error parsing progress for {ticker}: {e}")
        return None


def main():
    """Главный цикл менеджера"""
    logger.info("="*80)
    logger.info("AUTO TICKER MANAGER - 100 TICKERS")
    logger.info("="*80)

    # Получить список тикеров
    available = get_available_tickers()
    logger.info(f"📊 Available tickers: {len(available)}")

    if not available:
        logger.error("❌ No tickers available!")
        return

    # Приоритетные тикеры (ликвидные)
    priority_tickers = ['SBER', 'GAZP', 'LKOH', 'NVTK', 'ROSN', 'TATN', 'VTBR',
                       'PLZL', 'SIBN', 'GMKN', 'MGNT', 'MTSS', 'ALRS', 'CHMF',
                       'NLMK', 'YNDX', 'POLY', 'PHOR', 'T', 'AFKS']

    # Сортировать: приоритетные сначала
    def ticker_sort_key(t):
        if t in priority_tickers:
            return (0, priority_tickers.index(t))
        return (1, t)

    available_sorted = sorted(available, key=ticker_sort_key)

    logger.info(f"📋 Priority order: {[t for t in available_sorted[:10]]}")

    # Главный цикл
    check_interval = 180  # 3 минуты
    max_concurrent = 4    # Максимум 4 тикера одновременно

    iteration = 0

    while True:
        iteration += 1
        logger.info(f"\n{'='*80}")
        logger.info(f"Iteration {iteration} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"{'='*80}")

        # Проверить статус
        completed = get_completed_tickers()
        running = get_running_tickers()

        # Добавить SBER если запущен через auto_monitor
        sber_running = False
        try:
            with open('auto_monitor.log', 'r') as f:
                if 'Progress:' in f.read()[-1000:]:
                    sber_running = True
                    if 'SBER' not in running:
                        running.append('SBER')
        except:
            pass

        logger.info(f"✅ Completed: {len(completed)}")
        logger.info(f"🔄 Running: {running}")
        logger.info(f"📊 Progress: {len(completed)}/{len(available)} tickers")

        # Проверить живые ли
        dead_tickers = []
        for ticker in running:
            if ticker == 'SBER':
                # SBER проверяется через auto_monitor
                continue

            if not check_ticker_alive(ticker):
                logger.warning(f"⚠️  {ticker} appears dead, removing from running")
                dead_tickers.append(ticker)
                cleanup_ticker(ticker)

        for ticker in dead_tickers:
            if ticker in running:
                running.remove(ticker)

        # Запустить новые если есть слоты
        slots_available = max_concurrent - len(running)
        if slots_available > 0:
            # Найти следующие тикеры для запуска
            pending = [t for t in available_sorted
                      if t not in completed and t not in running]

            if pending:
                # Запустить до slots_available тикеров
                launched = 0
                for ticker in pending:
                    if launched >= slots_available:
                        break

                    # Проверить что данные существуют
                    if not Path(f'data/historical/{ticker}.csv').exists():
                        logger.warning(f"⚠️  No data for {ticker}, skipping")
                        completed.append(ticker)  # Mark as completed to skip
                        continue

                    pid = launch_ticker(ticker)
                    if pid:
                        running.append(ticker)
                        launched += 1

                        if launched >= slots_available:
                            break

        # Показать прогресс текущих
        if running:
            logger.info(f"\n📈 Current progress:")
            for ticker in running:
                progress = get_ticker_progress(ticker)
                if progress is not None:
                    logger.info(f"  {ticker}: {progress:,} tested")
                else:
                    logger.info(f"  {ticker}: starting...")

        # Проверить завершение
        if len(completed) >= len(available):
            logger.info("\n" + "="*80)
            logger.info("🎉 ALL TICKERS COMPLETED!")
            logger.info("="*80)

            # Финальная статистика
            logger.info(f"\n✅ Completed: {len(completed)} tickers")
            logger.info(f"📁 Results in: results_test/")

            break

        # Подождать перед следующей проверкой
        logger.info(f"\n⏳  Waiting {check_interval}s...")
        time.sleep(check_interval)

    logger.info("AUTO TICKER MANAGER finished")


if __name__ == '__main__':
    main()
