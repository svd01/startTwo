#!/usr/bin/env python3
"""
Checkpoint Manager - автономная работа с восстановлением
========================================================

Позволяет:
- Сохранять прогресс после каждого тикера
- Восстанавливаться после ошибок
- Продолжать с прерванного места
"""

import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)


class CheckpointManager:
    """Менеджер checkpoint'ов для автономной работы"""

    def __init__(self, checkpoint_dir: str = "checkpoints"):
        """
        Args:
            checkpoint_dir: директория для сохранения checkpoint'ов
        """
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        self.state_file = self.checkpoint_dir / "state.json"
        self.state = self._load_state()

        logger.info(f"Checkpoint manager initialized: {self.checkpoint_dir}")

    def _load_state(self) -> Dict[str, Any]:
        """Загрузить состояние"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                logger.info(f"Loaded state: {len(state.get('completed_tickers', []))} completed")
                return state
            except Exception as e:
                logger.error(f"Error loading state: {e}")
                return {}
        return {}

    def _save_state(self):
        """Сохранить состояние"""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(self.state, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving state: {e}")

    def get_completed_tickers(self) -> List[str]:
        """Получить список завершенных тикеров"""
        return self.state.get('completed_tickers', [])

    def get_remaining_tickers(self, all_tickers: List[str]) -> List[str]:
        """Получить список оставшихся тикеров"""
        completed = set(self.get_completed_tickers())
        return [t for t in all_tickers if t not in completed]

    def save_ticker_checkpoint(self, ticker: str, results: List[Dict]):
        """
        Сохранить checkpoint после тикера

        Args:
            ticker: тикер
            results: результаты оптимизации
        """
        checkpoint_file = self.checkpoint_dir / f"{ticker}_checkpoint.json"

        checkpoint = {
            'ticker': ticker,
            'timestamp': datetime.now().isoformat(),
            'results': results,
            'status': 'completed'
        }

        try:
            with open(checkpoint_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)

            # Обновить состояние
            if 'completed_tickers' not in self.state:
                self.state['completed_tickers'] = []

            if ticker not in self.state['completed_tickers']:
                self.state['completed_tickers'].append(ticker)
                self.state['last_updated'] = datetime.now().isoformat()

            self._save_state()

            logger.info(f"✅ Checkpoint saved: {ticker} ({len(results)} results)")

        except Exception as e:
            logger.error(f"❌ Error saving checkpoint for {ticker}: {e}")

    def load_ticker_checkpoint(self, ticker: str) -> Optional[List[Dict]]:
        """Загрузить checkpoint тикера"""
        checkpoint_file = self.checkpoint_dir / f"{ticker}_checkpoint.json"

        if checkpoint_file.exists():
            try:
                with open(checkpoint_file, 'r') as f:
                    results = json.load(f)
                logger.info(f"📥 Checkpoint loaded: {ticker} ({len(results)} results)")
                return results
            except Exception as e:
                logger.error(f"❌ Error loading checkpoint for {ticker}: {e}")

        return None

    def save_error(self, ticker: str, error: str):
        """Сохранить информацию об ошибке"""
        error_file = self.checkpoint_dir / f"{ticker}_error.json"

        error_data = {
            'ticker': ticker,
            'timestamp': datetime.now().isoformat(),
            'error': error,
            'status': 'failed'
        }

        try:
            with open(error_file, 'w') as f:
                json.dump(error_data, f, indent=2)
            logger.error(f"❌ Error saved for {ticker}: {error}")
        except Exception as e:
            logger.error(f"❌ Error saving error for {ticker}: {e}")

    def get_failed_tickers(self) -> List[str]:
        """Получить список тикеров с ошибками"""
        failed = []
        for file in self.checkpoint_dir.glob("*_error.json"):
            ticker = file.stem.replace("_error", "")
            failed.append(ticker)
        return failed

    def get_progress_summary(self) -> Dict[str, Any]:
        """Получить сводку прогресса"""
        completed = self.get_completed_tickers()
        failed = self.get_failed_tickers()

        return {
            'completed': len(completed),
            'failed': len(failed),
            'total_processed': len(completed) + len(failed),
            'completed_tickers': completed,
            'failed_tickers': failed,
            'last_updated': self.state.get('last_updated')
        }

    def reset(self):
        """Сбросить всю checkpoint информацию"""
        import shutil
        if self.checkpoint_dir.exists():
            shutil.rmtree(self.checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.state = {}
        logger.info("🔄 Checkpoints reset")

    def print_summary(self):
        """Вывести сводку прогресса"""
        summary = self.get_progress_summary()

        print("\n" + "="*80)
        print(" CHECKPOINT SUMMARY")
        print("="*80)
        print(f"✅ Completed: {summary['completed']}")
        print(f"❌ Failed: {summary['failed']}")
        print(f"📊 Total processed: {summary['total_processed']}")
        print(f"🕐 Last updated: {summary['last_updated']}")

        if summary['failed_tickers']:
            print(f"\n❌ Failed tickers:")
            for ticker in summary['failed_tickers']:
                print(f"   - {ticker}")

        print("="*80 + "\n")
