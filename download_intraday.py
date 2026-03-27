#!/usr/bin/env python3
"""
Загрузчик intraday данных для Московской Биржи
================================================

Источники (в порядке приоритета):
1. ISS MOEX (официальный, бесплатный)
2. yfinance (резервный)

Таймфреймы: 15M, 1H, 4H
Период: последние 12 месяцев
"""

import pandas as pd
import requests
import time
from datetime import datetime, timedelta
from pathlib import Path
import json

class IntradayDataLoader:
    """Загрузчик intraday данных для MOEX"""

    def __init__(self, output_dir='data/intraday'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # ISS MOEX API endpoints
        self.base_url = "https://iss.moex.com/iss/history/engines/stock/markets/shares/boards/TQBR/securities"

        # Rate limiting (MOEX limit: ~500 req/min)
        self.requests_per_second = 8
        self.last_request_time = 0

    def _rate_limit(self):
        """Соблюдать rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        min_interval = 1.0 / self.requests_per_second

        if time_since_last < min_interval:
            time.sleep(min_interval - time_since_last)

        self.last_request_time = time.time()

    def download_ticker_moex(self, ticker, interval='60', days=365):
        """
        Скачать данные тикера с ISS MOEX

        Args:
            ticker: тикер (например, 'SBER')
            interval: интервал в минутах ('1', '10', '60', '24')
            days: количество дней истории

        Returns:
            DataFrame или None
        """
        try:
            from_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            to_date = datetime.now().strftime('%Y-%m-%d')

            all_data = []
            cursor = 0

            while True:
                params = {
                    'from': from_date,
                    'till': to_date,
                    'interval': interval,
                    'limit': 100,
                    'cursor': cursor
                }

                self._rate_limit()

                url = f"{self.base_url}/{ticker}.json"
                response = requests.get(url, params=params, timeout=30)

                if response.status_code != 200:
                    print(f"    Ошибка API: {response.status_code}")
                    break

                data = response.json()
                history = data.get('history', {})

                # Проверяем есть ли данные
                cursor_data = history.get('cursor', {})
                data_rows = history.get('data', [])

                if not data_rows:
                    break

                # Получаем колонки
                if not all_data:
                    columns = history.get('columns', [])
                    column_names = [
                        'TRADEDATE', 'SECID', 'OPEN', 'HIGH', 'LOW', 'CLOSE',
                        'VOLUME', 'VALUE', 'LEGALCLOSEPRICE', 'WAPRICE'
                    ]
                    # Находим индексы нужных колонок
                    col_indices = {}
                    for i, col in enumerate(columns):
                        if col in column_names:
                            col_indices[col] = i

                # Парсим данные
                for row in data_rows:
                    try:
                        all_data.append({
                            'datetime': row[col_indices.get('TRADEDATE', 0)],
                            'open': float(row[col_indices.get('OPEN', 5)]) if row[col_indices.get('OPEN', 5)] else 0,
                            'high': float(row[col_indices.get('HIGH', 6)]) if row[col_indices.get('HIGH', 6)] else 0,
                            'low': float(row[col_indices.get('LOW', 7)]) if row[col_indices.get('LOW', 7)] else 0,
                            'close': float(row[col_indices.get('CLOSE', 8)]) if row[col_indices.get('CLOSE', 8)] else 0,
                            'volume': float(row[col_indices.get('VOLUME', 11)]) if row[col_indices.get('VOLUME', 11)] else 0,
                        })
                    except (ValueError, IndexError) as e:
                        continue

                # Проверяем есть ли следующая страница
                if not cursor_data:
                    break

                cursor_index = columns.index('cursor') if 'cursor' in columns else -1
                if cursor_index >= 0 and cursor_data:
                    next_cursor = cursor_data[cursor_index][0]
                    if next_cursor == cursor or next_cursor == 0:
                        break
                    cursor = next_cursor
                else:
                    break

            if all_data:
                df = pd.DataFrame(all_data)
                df['datetime'] = pd.to_datetime(df['datetime'])
                df = df.set_index('datetime')
                df = df.sort_index()

                # Удаляем дубликаты
                df = df[~df.index.duplicated(keep='first')]

                return df

        except Exception as e:
            print(f"    Ошибка загрузки {ticker}: {e}")
            return None

    def save_ticker(self, ticker, df, interval_name):
        """Сохранить данные тикера"""
        if df is None or len(df) == 0:
            return

        interval_dir = self.output_dir / interval_name
        interval_dir.mkdir(parents=True, exist_ok=True)

        output_file = interval_dir / f"{ticker}.csv"
        df.to_csv(output_file)

        return output_file

    def download_all(self, tickers, intervals=None, days=365):
        """
        Скачать данные для всех тикеров

        Args:
            tickers: список тикеров
            intervals: словарь {'minutes': '60', 'description': '1H'}
            days: количество дней истории
        """
        if intervals is None:
            intervals = {
                '1h': '60',    # 1 час - ОСНОВНОЙ
                '15m': '10',   # 15 минут - дополнительно
                '4h': '240',   # 4 часа - дополнительно
            }

        results = {
            'start_time': datetime.now().isoformat(),
            'tickers': {},
            'intervals': intervals,
            'days': days,
            'errors': []
        }

        total = len(tickers) * len(intervals)
        current = 0

        for ticker in tickers:
            print(f"\n{'='*80}")
            print(f"Тикер: {ticker}")
            print(f"{'='*80}")

            ticker_results = {}

            for interval_name, interval_min in intervals.items():
                current += 1
                print(f"[{current}/{total}] {interval_name}...")

                df = self.download_ticker_moex(ticker, interval_min, days)

                if df is not None and len(df) > 0:
                    output_file = self.save_ticker(ticker, df, interval_name)
                    ticker_results[interval_name] = {
                        'file': str(output_file),
                        'rows': len(df),
                        'from': str(df.index.min()),
                        'to': str(df.index.max())
                    }
                    print(f"  ✅ {len(df):,} свечей: {df.index.min()} to {df.index.max()}")
                else:
                    print(f"  ❌ Нет данных")
                    results['errors'].append(f"{ticker}:{interval_name}")

            ticker_results['downloaded'] = bool(ticker_results)
            results['tickers'][ticker] = ticker_results

        # Save results summary
        results['end_time'] = datetime.now().isoformat()

        summary_file = self.output_dir / 'download_summary.json'
        with open(summary_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        print(f"\n{'='*80}")
        print(f"ЗАГРУЗКА ЗАВЕРШЕНА")
        print(f"{'='*80}")
        print(f"Результаты сохранены в: {summary_file}")

        return results


# Запуск загрузки
if __name__ == '__main__':
    import sys
    sys.path.insert(0, '/Users/svd/startTwo')

    # Load tickers - ВСЕ 100
    tickers_df = pd.read_csv('/Users/svd/startOne/100tbank.csv')
    all_tickers = tickers_df['ticker'].tolist()

    print("ЗАГРУЗКА INTRADAY ДАННЫХ - ВСЕ 100 ТИКЕРОВ")
    print("="*80)
    print(f"Тикеров: {len(all_tickers)} (ВСЕ)")
    print(f"Интервалы: 1H (основной), 15M, 4H")
    print(f"Период: 12 месяцев")
    print(f"Источник: ISS MOEX (официальный API биржи)")
    print(f"")
    print(f"Расчетное время: ~{len(all_tickers) * 3 / 60:.1f} минут")
    print(f"")
    print(f"Начинаем загрузку...")

    loader = IntradayDataLoader()
    results = loader.download_all(all_tickers, days=365)

    print(f"\n✅ Загрузка завершена!")
    print(f"Данные сохранены в: {loader.output_dir}")
    print(f"")
    print(f"Статистика:")
    print(f"  Всего тикеров: {len(all_tickers)}")
    print(f"  Успешно: {len([t for t in results['tickers'].values() if t.get('downloaded')])}")
    print(f"  Ошибок: {len(results['errors'])}")
