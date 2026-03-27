#!/usr/bin/env python3
"""
Проверка доступности intraday данных из разных источников
============================================
"""

import pandas as pd
import requests
import time
from datetime import datetime, timedelta

# Load tickers
tickers_df = pd.read_csv('/Users/svd/startOne/100tbank.csv')
tickers = tickers_df['ticker'].tolist()[:10]  # Проверим первые 10 для теста

test_ticker = 'SBER'  # Сбербанк - ликвидный тикер
print(f"Тестовый тикер: {test_ticker}")
print("="*80)

# =============================================================================
# 1. Проверка ISS MOEX (официальный API биржи)
# =============================================================================
print("\n1. ISS MOEX (iss.moex.com)")
print("-"*80)

try:
    # Проверка доступных интервалов для тикера
    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{test_ticker}.json"

    response = requests.get(url, timeout=10)
    if response.status_code == 200:
        data = response.json()
        print(f"✅ MOEX API доступен")

        # Проверим какие данные есть
        securities = data.get('securities', {}).get('data', [])
        if securities:
            sec = securities[0]
            print(f"   Тикер: {sec[0]} ({sec[2]})")
            print(f"   Lot size: {sec[4]}")
            print(f"   Декремент: {sec[24]}")

        # Проверим available boards
        boards = data.get('boards', {}).get('data', [])
        print(f"   Available boards: {len(boards)}")
        for board in boards[:5]:
            print(f"     - {board[1]} ({board[2]})")

    else:
        print(f"❌ MOEX API недоступен: {response.status_code}")

except Exception as e:
    print(f"❌ MOEX API ошибка: {e}")

# =============================================================================
# 2. Проверка данных OHLCV для разных интервалов
# =============================================================================
print(f"\n2. Доступные интервалы (ISS MOEX history)")
print("-"*80)

intervals = [
    ('1', '1 мин'),
    ('10', '10 мин'),
    ('60', '1 час'),
    ('24', '1 день'),
    ('4h', '4 часа'),  # Возможно
    ('1h', '1 час'),   # Возможно
]

for interval, name in intervals[:4]:  # Проверим несколько
    try:
        # Формируем URL для получения данных
        from_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        to_date = datetime.now().strftime('%Y-%m-%d')

        url = f"https://iss.moex.com/iss/history/engines/stock/markets/shares/boards/TQBR/securities/{test_ticker}.json"
        params = {
            'from': from_date,
            'till': to_date,
            'interval': interval,
            'limit': 100
        }

        response = requests.get(url, params=params, timeout=10)

        if response.status_code == 200:
            data = response.json()
            history = data.get('history', {})
            cursor = history.get('cursor', {})
            data_rows = history.get('data', [])

            if data_rows:
                print(f"✅ Интервал {name} ({interval}): {len(data_rows)} свечей доступно")

                # Проверим структуру данных
                if len(data_rows) > 0:
                    cols = history.get('columns', [])
                    print(f"   Колонки: {cols}")
            else:
                print(f"❌ Интервал {name} ({interval}): нет данных")
        else:
            print(f"⚠️ Интервал {name} ({interval}): ошибка {response.status_code}")

        time.sleep(0.5)  # Rate limiting

    except Exception as e:
        print(f"❌ Интервал {name} ({interval}): {e}")

# =============================================================================
# 3. Проверка yfinance
# =============================================================================
print(f"\n3. yfinance (Yahoo Finance)")
print("-"*80)

try:
    import yfinance as yf

    ticker_obj = yf.Ticker(f"{test_ticker}.ME")

    # Проверим разные интервалы
    for interval in ['15m', '1h', '4h', '1d']:
        try:
            data = yf.download(f"{test_ticker}.ME", interval=interval, period='1mo', progress=False)

            if len(data) > 0:
                print(f"✅ yfinance {interval}: {len(data)} свечей за последний месяц")
                print(f"   Период: {data.index.min()} to {data.index.max()}")
                print(f"   Колонки: {list(data.columns)}")
            else:
                print(f"❌ yfinance {interval}: нет данных")

            time.sleep(1)

        except Exception as e:
            print(f"❌ yfinance {interval}: {e}")

except ImportError:
    print("❌ yfinance не установлен: pip install yfinance")

# =============================================================================
# 4. Оценка объема данных
# =============================================================================
print(f"\n4. Оценка объема данных для загрузки")
print("-"*80)

# Расчет для 100 тикеров
avg_days = 1488  # Из анализа CSV

# Assume 1H data - примерно 6-8 торговых часов в день
hours_per_day = 8  # Торговый день 10:00-18:00
days_per_year = 250

# 1H данные
total_hours_1h = avg_days * hours_per_day
total_hours_1h_all = total_hours_1h * 100

# 15M данные
bars_15m_per_hour = 4
total_bars_15m = total_hours_1h * bars_15m_per_hour
total_bars_15m_all = total_bars_15m * 100

print(f"Для 100 тикеров (~{avg_days} дней в среднем):")
print(f"  1H данные: {total_hours_1h:,} часов на тикер × 100 = {total_hours_1h_all:,} часов всего")
print(f"  15M данные: {total_bars_15m:,} свечей на тикер × 100 = {total_bars_15m_all:,} свечей всего")

# Размер данных
bytes_per_bar = 100  # Примерно 100 байт на свечу
size_15m_all = total_bars_15m_all * bytes_per_bar
size_15m_all_mb = size_15m_all / (1024*1024)

print(f"\nОбъем данных (15M): {size_15m_all_mb:.1f} MB")

# Время загрузки
requests_per_second = 10  # Conservative rate limit
seconds_to_download = total_hours_1h_all / requests_per_second / 3600

print(f"\nВремя загрузки (при {requests_per_second} req/sec): {seconds_to_download:.1f} часов")

print(f"\n5. Рекомендации")
print("-"*80)
print("✅ ИСПОЛЬЗОВАТЬ 1H таймфрейм:")
print("   - Объем: ~1M часов данных для 100 тикеров")
print("   - Время загрузки: ~30 часов при conservative rate limits")
print("   - Доступность: Хорошо через ISS MOEX")
print("   - Качество: Официальные данные биржи")

print(f"\n⚠️  15M таймфрейм:")
print(f"   - Объем: ~{total_bars_15m_all:,} свечей ({size_15m_all_mb:.0f} MB)")
print(f"   - Время загрузки: {seconds_to_download*4:.1f}+ часов (4x больше данных)")
print(f"   - Проблемы: Больше ограничений API, больше времени")

print(f"\n❌ НЕ РЕКОМЕНДУЕТСЯ:")
print(f"   - 4H: Мало данных для внутридневной торговли")
print(f"   - Tick data: Очень большой объем, сложная загрузка")

print(f"\n6. Итоговая стратегия")
print("-"*80)
print("🎯 ОПТИМАЛЬНЫЙ ВАРИАНТ:")
print("   1. Загружать 1H данные из ISS MOEX (официальный источник)")
print("   2. Период: последние 12 месяцев (вместо 3-х лет для daily)")
print("   3. Начать с топ-20 ликвидных тикеров")
print("   4. Постепенно расширять до всех 100 тикеров")
print("   5. Кэшировать данные для быстрого доступа")
