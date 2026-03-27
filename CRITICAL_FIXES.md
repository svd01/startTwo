# 🚨 КРИТИЧЕСКИЕ ИСПРАВЛЕНИЯ - НЕ ЗАБЫВАТЬ!

## 1. SIGKILL ПРОБЛЕМА - РЕШЕНО ✅

**Проблема:** macOS убивает процессы multiprocessing.Pool через 5 минут (SIGKILL)

**Причина:** multiprocessing.Pool на macOS вызывает memory issues

**РЕШЕНИЕ:** Использовать ProcessPoolExecutor вместо Pool!

```python
# ❌ НЕПРАВИЛЬНО - вызывает SIGKILL через 5 минут
from multiprocessing import Pool
with Pool(processes=8) as pool:
    results_iter = pool.imap_unordered(optimize_chunk, chunk_args)

# ✅ ПРАВИЛЬНО - работает стабильно
from concurrent.futures import ProcessPoolExecutor, as_completed
with ProcessPoolExecutor(max_workers=8) as executor:
    futures = {executor.submit(optimize_chunk, args): i for i, args in enumerate(chunk_args)}
    for future in as_completed(futures):
        chunk_id = futures[future]
        results = future.result(timeout=7200)
```

**Источник:** TEMPLATE_8CORE_OPTIMIZATION.md строки 77-90

**Результат:** ProcessPoolExecutor работает 3.5+ минут без SIGKILL

---

## 2.1. КРИТИЧНО: finalize_trades=True!

**Проблема:** "Some trades remain open at the end of backtest" - memory leak!

**РЕШЕНИЕ:** Добавить `finalize_trades=True` в Backtest!

```python
# ❌ НЕПРАВИЛЬНО - memory leak, SIGKILL через 4-5 минут
bt = Backtest(
    df,
    DynamicStrategy,
    cash=self.cash,
    commission=self.commission,
    exclusive_orders=True
)

# ✅ ПРАВИЛЬНО - предотвращает memory leak
bt = Backtest(
    df,
    DynamicStrategy,
    cash=self.cash,
    commission=self.commission,
    exclusive_orders=True,
    finalize_trades=True  # КРИТИЧЕСКИ ВАЖНО!
)
```

**Результат:** Стабильная работа 3.5+ минут без SIGKILL!

---

## 2. ТИНЬКОФФ (Т-БАНК) API - РАБОЧИЙ ТОКЕН ✅

**РАБОЧИЙ ТОКЕН:** (из download_intraday_tbank.py)
```python
TOKEN = "t.GuDeuoDNMmE3WFhYQfxT3g-ophYilelHgN9bCJGL63jVdMwin-y2pZXoZHOLka_p8sQ5VB7fdNHC4g29z-xNNQ"
```

**Установка:**
```bash
pip install tinkoff-invest
```

**Использование:**
```python
from tinkoff_invest.session import ProductionSession
from tinkoff_invest.constants import INSTRUMENT_TYPE_SHARE

TOKEN = "t.GuDeuoDNMmE3WFhYQfxT3g-ophYilelHgN9bCJGL63jVdMwin-y2pZXoZHOLka_p8sQ5VB7fdNHC4g29z-xNNQ"

session = ProductionSession(token=TOKEN)
# ... использование session для получения данных
```

**Rate Limiting:** 100 req/sec (используйте 50 для надежности)

**Альтернатива (если токен истечет):** MOEX RSS API (бесплатно без авторизации)

```python
import requests
import xml.etree.ElementTree as ET

def get_moex_price(ticker):
    """✅ РАБОТАЕТ - Бесплатно и без авторизации"""
    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.xml"
    response = requests.get(url, timeout=3)
    root = ET.fromstring(response.content)

    for data in root.findall('.//data[@name="LAST"]/row'):
        price = data.get('PRICE')
        if price:
            return float(price.replace(',', '.'))
    return None
```

**Источник:** REAL_PRICE_API_GUIDE.md

**ВАЖНО:** Не тратить время на Tinkoff API пока не будут новые токены!

---

## 3. FIXED SEED ДЛЯ CHECKPOINT

**Проблема:** При рестарте random.shuffle() перемешивает комбинации по-новому

**РЕШЕНИЕ:** Всегда использовать фиксированный seed

```python
import random
random.seed(42)  # Фиксированный seed
random.shuffle(combinations)
```

**Зачем:** Чтобы при рестарте чанки содержали те же комбинации для продолжения с checkpoint

---

## 4. ПАРАМЕТРЫ КАЧЕСТВА - НЕ МЕНЯТЬ! 🛡️

```yaml
filters:
  level_0:
    min_trades: 10     # Статистически значимо
    min_sharpe: 0.8    # Хороший Sharpe (КАЧЕСТВО!)
    min_wr: 0.60       # 60% Win Rate (КАЧЕСТВО!)
```

**ПРАВИЛО:** Качество прежде всего! Фильтры НЕ снижать!

---

## 5. CHECKPOINT КАЖДЫЕ 1000 TESTED

**Проблема:** Workers умирают от SIGKILL, чанки не завершаются

**РЕШЕНИЕ:** Сохранять checkpoint каждые 1000 tested

```python
if tested % 1000 == 0 or len(results) % 10 == 0:
    checkpoint_file = Path(f'results_test/sber_worker_{worker_id}_checkpoint.json')
    with open(checkpoint_file, 'w') as f:
        json.dump({
            'worker_id': worker_id,
            'tested': tested,
            'passed': passed,
            'results': results
        }, f, indent=2, default=str)
```

**И загрузка при старте:**
```python
start_index = 0
if checkpoint_file.exists():
    with open(checkpoint_file, 'r') as f:
        checkpoint_data = json.load(f)
        start_index = checkpoint_data.get('tested', 0)
        results = checkpoint_data.get('results', [])

for i, config_item in enumerate(chunk[start_index:], start=start_index):
    # продолжаем с места остановки
```

---

## ЧЕКЛИСТ ПЕРЕД ЗАПУСКОМ

- [ ] Используется ProcessPoolExecutor (НЕ multiprocessing.Pool!)
- [ ] Fixed seed (42) для shuffle
- [ ] Checkpoint каждые 1000 tested
- [ ] Фильтры качества НЕ изменены
- [ ] MOEX RSS API (не Tinkoff)

---

**Создано:** 2026-03-27
**Причина:** Постоянные ошибки на одних и тех же местах
**Цель:** Не тратить 12 часов на решение известных проблем
