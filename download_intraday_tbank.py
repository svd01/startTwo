#!/usr/bin/env python3
"""
Загрузчик intraday данных через Т-Банк API
==========================================

Источники:
- Т-Банк Invest API (новая версия)
- Период: до 1 года истории для часовых данных
- Интервалы: 1 мин, 5 мин, 15 мин, 1 час, 2 часа, 4 часа

Токен: из первого проекта
"""

import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
import time
import json

try:
    from tinkoff_invest.session import ProductionSession
    from tinkoff_invest.models.types import SubscriptionInterval
    from tinkoff_invest.models.candle import Candle
    TBANK_AVAILABLE = True
except ImportError as e:
    TBANK_AVAILABLE = False
    print(f"❌ Установите tinkoff-invest: pip install tinkoff-invest ({e})")

# =============================================================================
# КОНФИГУРАЦИЯ
# =============================================================================

# Токен из первого проекта
TOKEN = "t.GuDeuoDNMmE3WFhYQfxT3g-ophYilelHgN9bCJGL63jVdMwin-y2pZXoZHOLka_p8sQ5VB7fdNHC4g29z-xNNQ"

# Пути
OUTPUT_DIR = Path('data/intraday_tbank')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TICKER_FILE = Path('/Users/svd/startOne/100tbank.csv')

# Rate limiting (Т-Банк лимиты - 100 req/sec для production)
REQUESTS_PER_SECOND = 50  # Консервативный лимит
last_request_time = 0

def rate_limit():
    """Соблюдать rate limiting"""
    global last_request_time
    current_time = time.time()
    time_since_last = current_time - last_request_time
    min_interval = 1.0 / REQUESTS_PER_SECOND

    if time_since_last < min_interval:
        time.sleep(min_interval - time_since_last)

    last_request_time = time.time()

# =============================================================================
# ЗАГРУЗКА ТИКЕРОВ
# =============================================================================

def load_tickers():
    """Загрузить тикеры с FIGI"""
    df = pd.read_csv(TICKER_FILE)

    # Фильтруем тикеры с FIGI
    df = df[df['figi'].notna() & (df['figi'] != '')]

    return df[['ticker', 'figi', 'name']].to_dict('records')

# =============================================================================
# ЗАГРУЗКА ДАННЫХ ИЗ Т-БАНК
# =============================================================================

def download_candles_tbank(figi, interval, days=365):
    """
    Скачать свечи из Т-Банк API

    Args:
        figi: FIGI инструмента
        interval: SubscriptionInterval (MINUTES_15, HOUR_1, HOUR_4)
        days: количество дней истории

    Returns:
        DataFrame или None
    """

    if not TBANK_AVAILABLE:
        return None

    try:
        rate_limit()

        session = ProductionSession(token=TOKEN)

        # Вычисляем даты
        to_date = datetime.now()
        from_date = to_date - timedelta(days=days)

        # Получаем свечи
        candles = session.get_candles(
            figi=figi,
            start_time=from_date,
            finish_time=to_date,
            interval=interval
        )

        if not candles:
            return None

        # Парсим данные
        data = []
        for candle in candles:
            # Конвертируем цены (Quotation -> decimal)
            # price имеет поля units и nano
            open_price = float(candle.open_price.units) + float(candle.open_price.nano) / 1e9
            high_price = float(candle.highest_price.units) + float(candle.highest_price.nano) / 1e9
            low_price = float(candle.lowest_price.units) + float(candle.lowest_price.nano) / 1e9
            close_price = float(candle.close_price.units) + float(candle.close_price.nano) / 1e9

            data.append({
                'datetime': candle.time,
                'open': open_price,
                'high': high_price,
                'low': low_price,
                'close': close_price,
                'volume': candle.volume
            })

        if data:
            df = pd.DataFrame(data)
            df['datetime'] = pd.to_datetime(df['datetime'])
            df = df.set_index('datetime')
            df = df.sort_index()
            return df

    except Exception as e:
        print(f"    Ошибка Т-Банк API: {e}")
        return None

# =============================================================================
# ПРОВЕРКА ИСТОЧНИКОВ
# =============================================================================

def check_tbank_api():
    """Проверить доступность Т-Банк API"""

    if not TBANK_AVAILABLE:
        print("❌ tinkoff_invest не установлен")
        return False

    print("\n" + "="*80)
    print("ПРОВЕРКА Т-БАНК API")
    print("="*80)

    try:
        # Тестируем на SBER
        test_figi = "BBG004730N88"  # SBER FIGI

        session = ProductionSession(token=TOKEN)

        # Пробуем получить часовые данные за неделю
        to_date = datetime.now()
        from_date = to_date - timedelta(days=7)

        candles = session.get_candles(
            figi=test_figi,
            start_time=from_date,
            finish_time=to_date,
            interval=SubscriptionInterval.HOUR_1
        )

        if candles:
            print(f"✅ Т-Банк API РАБОТАЕТ!")
            print(f"   Получено {len(candles)} часовых свечей за неделю")

            # Проверяем период
            if candles:
                first = candles[0].time
                last = candles[-1].time
                print(f"   Период: {first} to {last}")

            return True
        else:
            print(f"⚠️ Т-Банк API доступен, но нет данных")
            return False

    except Exception as e:
        print(f"❌ Ошибка Т-Банк API: {e}")
        import traceback
        traceback.print_exc()
        return False

# =============================================================================
# ЗАГРУЗКА ВСЕХ ТИКЕРОВ
# =============================================================================

def download_all(tickers, intervals=None, max_days=365):
    """
    Скачать данные для всех тикеров

    Args:
        tickers: список тикеров с FIGI
        intervals: словарь {'name': {'interval': SubscriptionInterval, 'days': int}}
        max_days: количество дней для максимума
    """

    if intervals is None:
        intervals = {
            '1h': {'interval': SubscriptionInterval.HOUR_1, 'days': 365},
            '15m': {'interval': SubscriptionInterval.MINUTES_15, 'days': 30},  # Меньше дней для 15m
            '4h': {'interval': SubscriptionInterval.HOUR_4, 'days': 365},
        }

    results = {
        'start_time': datetime.now().isoformat(),
        'tickers': {},
        'intervals': {k: v['days'] for k, v in intervals.items()},
        'errors': []
    }

    total = len(tickers) * len(intervals)
    current = 0

    for ticker_info in tickers:
        ticker = ticker_info['ticker']
        figi = ticker_info['figi']
        name = ticker_info['name']

        print(f"\n{'='*80}")
        print(f"Тикер: {ticker} ({name})")
        print(f"FIGI: {figi}")
        print(f"{'='*80}")

        ticker_results = {}

        for interval_name, interval_config in intervals.items():
            current += 1
            print(f"[{current}/{total}] {interval_name}...")

            df = download_candles_tbank(
                figi,
                interval_config['interval'],
                days=interval_config['days']
            )

            if df is not None and len(df) > 0:
                # Сохраняем
                interval_dir = OUTPUT_DIR / interval_name
                interval_dir.mkdir(parents=True, exist_ok=True)

                output_file = interval_dir / f"{ticker}.csv"
                df.to_csv(output_file)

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

    # Сохраняем результаты
    results['end_time'] = datetime.now().isoformat()

    summary_file = OUTPUT_DIR / 'download_summary.json'
    with open(summary_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)

    print(f"\n{'='*80}")
    print(f"ЗАГРУЗКА ЗАВЕРШЕНА")
    print(f"{'='*80}")
    print(f"Результаты сохранены в: {summary_file}")

    return results

# =============================================================================
# ГЛАВНАЯ ФУНКЦИЯ
# =============================================================================

def main():
    print("="*80)
    print("ЗАГРУЗКА INTRADY ДАННЫХ - Т-БАНК API")
    print("="*80)

    # 1. Проверяем API
    if not check_tbank_api():
        print("\n❌ Т-Банк API недоступен, выходим")
        return

    # 2. Загружаем тикеры
    print("\n" + "="*80)
    print("ЗАГРУЗКА СПИСКА ТИКЕРОВ")
    print("="*80)

    tickers = load_tickers()

    print(f"✅ Загружено {len(tickers)} тикеров с FIGI")

    # Показываем примеры
    print(f"\nПримеры тикеров:")
    for t in tickers[:5]:
        print(f"  {t['ticker']}: {t['figi']} - {t['name']}")

    # 3. Загружаем данные
    print(f"\n{'='*80}")
    print(f"ЗАГРУЗКА ДАННЫХ")
    print(f"{'='*80}")
    print(f"Тикеров: {len(tickers)}")
    print(f"Интервалы: 1H (365 дней), 15M (30 дней), 4H (365 дней)")
    print(f"Источник: Т-Банк Invest API")
    print(f"")

    results = download_all(tickers, max_days=365)

    # 4. Статистика
    print(f"\n{'='*80}")
    print(f"СТАТИСТИКА")
    print(f"{'='*80}")
    print(f"Всего тикеров: {len(tickers)}")
    print(f"Успешно: {len([t for t in results['tickers'].values() if t.get('downloaded')])}")
    print(f"Ошибок: {len(results['errors'])}")

    print(f"\n✅ Загрузка завершена!")
    print(f"Данные сохранены в: {OUTPUT_DIR}")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n⚠️ Прервано пользователем")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
