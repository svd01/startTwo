#!/usr/bin/env python3
"""
AUTONOMOUS BATCH PROCESSING - 100 TICKERS
==========================================
- 8 тикеров одновременно (8 ядер)
- 12 групп по 8 тикеров + 1 группа из 4
- ~4.5 часов на группу
- Итого: ~2.3 дня непрерывной работы
"""

import sys
import os
from pathlib import Path
import subprocess
import time
import logging
from datetime import datetime
import json
import shutil

# CRITICAL: Use fork for macOS
try:
    import multiprocessing
    multiprocessing.set_start_method('fork', force=False)
except RuntimeError:
    pass


def setup_logging():
    """Настроить логирование"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler('batch_100_tickers.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def load_tickers():
    """Загрузить 100 тикеров"""
    ticker_file = Path('tickers_2024_2025.csv')
    if not ticker_file.exists():
        raise FileNotFoundError(f"Ticker file not found: {ticker_file}")

    with open(ticker_file) as f:
        lines = f.readlines()

    # Skip header if exists
    if lines[0].startswith('ticker'):
        lines = lines[1:]

    tickers = [line.strip() for line in lines if line.strip()]
    return tickers


def create_ticker_group_file(tickers, group_id):
    """Создать файл с группой тикеров"""
    filename = f'tickers_group_{group_id}.csv'
    with open(filename, 'w') as f:
        f.write('ticker\n')
        for ticker in tickers:
            f.write(f'{ticker}\n')
    return filename


def run_group(tickers, group_id, logger):
    """Запустить группу тикеров"""
    group_name = f"Group_{group_id+1}"
    logger.info("="*80)
    logger.info(f"STARTING {group_name}: {', '.join(tickers)}")
    logger.info("="*80)

    # Create ticker file for this group
    ticker_file = create_ticker_group_file(tickers, group_id)

    # Create config for this group
    config_file = f'config_group_{group_id}.yaml'
    shutil.copy('config_test_one_ticker.yaml', config_file)

    # Update config to use group ticker file
    with open(config_file, 'r') as f:
        config_content = f.read()

    config_content = config_content.replace('tickers_file: "test_ticker.csv"',
                                          f'tickers_file: "{ticker_file}"')

    with open(config_file, 'w') as f:
        f.write(config_content)

    # Create run script for this group
    script_file = f'run_group_{group_id}_8cores.py'
    shutil.copy('run_SBER_8cores_fork.py', script_file)

    # Update script to use group config
    with open(script_file, 'r') as f:
        script_content = f.read()

    script_content = script_content.replace("'config_test_one_ticker.yaml'",
                                          f"'{config_file}'")
    script_content = script_content.replace("'data/historical/SBER.csv'",
                                          "'data/historical/{ticker}.csv'")

    # Update log file
    script_content = script_content.replace("'sber_8cores.log'",
                                          f"'group_{group_id}_8cores.log'")

    # Update results file
    script_content = script_content.replace("Path('results_test') / 'sber_8cores_results.json'",
                                          f"Path('results_test') / 'group_{group_id}_results.json'")

    with open(script_file, 'w') as f:
        f.write(script_content)

    # Make executable
    os.chmod(script_file, 0o755)

    # Start the group
    logger.info(f"Starting {group_name} at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    start_time = time.time()

    try:
        # Run in background with nohup
        log_file = f'group_{group_id}_output.log'
        cmd = f"nohup python3 {script_file} > {log_file} 2>&1 & echo $!"

        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        pid = result.stdout.strip()

        logger.info(f"{group_name} started with PID: {pid}")

        # Save PID for monitoring
        pid_file = f'group_{group_id}_pid.txt'
        with open(pid_file, 'w') as f:
            f.write(pid)

        return pid, log_file

    except Exception as e:
        logger.error(f"Failed to start {group_name}: {e}")
        return None, None


def monitor_group(group_id, logger):
    """Мониторинг группы тикеров"""
    group_name = f"Group_{group_id+1}"
    log_file = f'group_{group_id}_output.log'
    pid_file = f'group_{group_id}_pid.txt'

    if not os.path.exists(pid_file):
        return False

    with open(pid_file) as f:
        pid = f.read().strip()

    # Check if process is running
    try:
        result = subprocess.run(['ps', '-p', pid], capture_output=True, text=True)
        if result.returncode == 0:
            # Process is running - check progress
            if os.path.exists(log_file):
                # Get last progress line
                result = subprocess.run(
                    f"grep -E 'Tested:|Completed' {log_file} | tail -1",
                    shell=True, capture_output=True, text=True
                )
                if result.stdout.strip():
                    logger.debug(f"{group_name} (PID {pid}): {result.stdout.strip()}")
            return True
        else:
            logger.info(f"{group_name} (PID {pid}) - Process completed")
            return False
    except Exception as e:
        logger.error(f"Error monitoring {group_name}: {e}")
        return False


def main():
    logger = setup_logging()

    logger.info("="*80)
    logger.info("AUTONOMOUS BATCH PROCESSING - 100 TICKERS")
    logger.info("="*80)

    # Load tickers
    tickers = load_tickers()
    logger.info(f"Loaded {len(tickers)} tickers")

    # Split into groups of 8
    GROUP_SIZE = 8
    groups = [tickers[i:i+GROUP_SIZE] for i in range(0, len(tickers), GROUP_SIZE)]

    logger.info(f"Split into {len(groups)} groups:")
    for i, group in enumerate(groups):
        logger.info(f"  Group {i+1}: {len(group)} tickers - {', '.join(group[:3])}{'...' if len(group) > 3 else ''}")

    # State management
    state_file = 'batch_state.json'
    state = {
        'current_group': 0,
        'completed_groups': [],
        'failed_groups': [],
        'start_time': datetime.now().isoformat()
    }

    # Resume from state if exists
    if os.path.exists(state_file):
        with open(state_file) as f:
            state = json.load(f)
        logger.info(f"Resuming from Group {state['current_group']+1}")
        logger.info(f"Completed: {state['completed_groups']}")

    total_start_time = time.time()

    # Process groups sequentially
    for group_idx in range(state['current_group'], len(groups)):
        group = groups[group_idx]
        group_name = f"Group_{group_idx+1}"

        logger.info("")
        logger.info("="*80)
        logger.info(f"PROCESSING {group_name} ({group_idx+1}/{len(groups)})")
        logger.info("="*80)

        # Start group
        pid, log_file = run_group(group, group_idx, logger)

        if pid is None:
            logger.error(f"Failed to start {group_name}")
            state['failed_groups'].append(group_idx)
            continue

        # Monitor group
        logger.info(f"Monitoring {group_name}...")

        check_interval = 300  # 5 minutes
        last_activity = time.time()

        while True:
            time.sleep(check_interval)

            # Check if still running
            is_running = monitor_group(group_idx, logger)

            if not is_running:
                logger.info(f"{group_name} completed!")
                state['completed_groups'].append(group_idx)
                break

            # Check for hang (no activity for 10 minutes)
            if os.path.exists(log_file):
                mtime = os.path.getmtime(log_file)
                if time.time() - mtime > 600:  # 10 minutes
                    logger.warning(f"{group_name} appears stuck - no log updates for 10 min")
                    # Could implement restart logic here

        # Update state
        state['current_group'] = group_idx + 1
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)

        # Small delay between groups
        time.sleep(30)

    # Final summary
    total_elapsed = time.time() - total_start_time
    logger.info("")
    logger.info("="*80)
    logger.info("ALL GROUPS COMPLETED!")
    logger.info("="*80)
    logger.info(f"Total time: {total_elapsed/3600:.2f} hours")
    logger.info(f"Completed groups: {len(state['completed_groups'])}/{len(groups)}")
    logger.info(f"Failed groups: {len(state['failed_groups'])}")

    if state['failed_groups']:
        logger.info(f"Failed groups: {state['failed_groups']}")


if __name__ == '__main__':
    main()
