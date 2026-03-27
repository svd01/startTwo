# ШАБЛОН: 8-ядерная оптимизация с fork (macOS)

## 🚀 Быстрый старт

```bash
# 1. Конфигурация
vim config_test_one_ticker.yaml
# Установите: train_days, test_days, n_periods

# 2. Запуск
nohup python3 run_SBER_8cores_fork.py > sber_8cores.log 2>&1 & echo $!

# 3. Мониторинг
tail -f sber_8cores.log | grep -E 'Tested|Passed|Chunk'
ps aux | grep run_SBER_8cores | grep -v grep

# 4. Статус
grep -E 'Tested:|Passed:' sber_8cores.log | tail -20
```

## ⚙️ Критические настройки

### 1. Multiprocessing method (ОБЯЗАТЕЛЬНО!)
```python
# run_SBER_8cores_fork.py - СТРОКОЙ 18-21
import multiprocessing
try:
    multiprocessing.set_start_method('fork', force=False)
except RuntimeError:
    pass
```

**Почему fork вместо spawn?**
- `fork`: Быстрый (копирует память), работает на macOS
- `spawn`: Медленный (новый интерпретатор), ~10x slower

### 2. DataFrame в каждом worker
```python
def optimize_chunk(args):
    """Worker функция - ВСЕ импорты внутри!"""
    chunk, config = args

    # Импорты внутри worker для fork
    import pandas as pd
    from optimization_system.core.optimizer import StrategyOptimizer

    # Загружаем данные в каждом worker
    df = pd.read_csv('data/historical/SBER.csv')
    # ... фильтры

    return results
```

**НЕ передавайте DataFrame через fork!** Вызовет pickle errors.

### 3. Shuffle для равномерного распределения
```python
# Перед split_combinations
import random
random.shuffle(combinations)
```

**Почему shuffle?** Без него первые чанки будут иметь только long-стратегии, последние только short.

### 4. Разделение на чанки
```python
def split_combinations(combinations, n_chunks):
    chunk_size = len(combinations) // n_chunks
    chunks = []
    for i in range(n_chunks):
        start = i * chunk_size
        end = start + chunk_size if i < n_chunks - 1 else len(combinations)
        chunks.append(combinations[start:end])
    return chunks
```

### 5. ProcessPoolExecutor
```python
from concurrent.futures import ProcessPoolExecutor, as_completed

with ProcessPoolExecutor(max_workers=n_chunks) as executor:
    futures = {executor.submit(optimize_chunk, args): i for i, args in enumerate(chunk_args)}
    for future in as_completed(futures):
        chunk_id = futures[future]
        try:
            results = future.result(timeout=7200)  # 2 hours
            all_results.extend(results)
        except Exception as e:
            logger.error(f"Chunk {chunk_id} failed: {e}")
```

## 📊 Walk-Forward конфигурация

### Вариант A: Быстро (тестирование)
```yaml
wf_configs:
  rolling:
    train_days: 200
    test_days: 180    # Мало сделок, быстрые тесты
    n_periods: 1
filters:
  level_0:
    min_trades: 4     # Низкие пороги
    min_sharpe: -1.0
    min_wr: 0.0
```

### Вариант B: Качество (рекомендуется) ✅
```yaml
wf_configs:
  rolling:
    train_days: 400    # Больше данных
    test_days: 360     # Год для валидного Sharpe
    n_periods: 1       # Качество > количество
filters:
  level_0:
    min_trades: 10     # Строгие фильтры
    min_sharpe: 0.2
    min_wr: 0.35
```

**Скорость:**
- Вариант A: ~11 минут на тикер
- Вариант B: ~5 часов на тикер (качественнее!)

## 🔧 Проблемы и решения

### Проблема 1: Используется только 1 ядро
**Симптом:** `ps aux` показывает 1 процесс с 100% CPU
**Причина:** Использован `threading` вместо `multiprocessing`
**Решение:**
```python
# ❌ НЕПРАВИЛЬНО
from threading import Thread
threads = [Thread(target=func) for _ in range(8)]

# ✅ ПРАВИЛЬНО
from concurrent.futures import ProcessPoolExecutor
with ProcessPoolExecutor(max_workers=8) as executor:
    ...
```

### Проблема 2: RuntimeError: bootstrap phase
**Симптом:** `An attempt has been made to start a new process before...`
**Причина:** Используется `spawn` method на macOS
**Решение:**
```python
# Добавить в начало файла (ПЕРЕД импортами!)
multiprocessing.set_start_method('fork', force=False)
```

### Проблема 3: DataFrame pickle error
**Симптом:** `ValueError: All arrays must be of the same length`
**Причина:** Попытка передать DataFrame через fork
**Решение:**
```python
# ❌ НЕПРАВИЛЬНО
df_data = df.to_dict('list')
chunk_args = [(chunk, df_data, config) for chunk in chunks]

# ✅ ПРАВИЛЬНО
chunk_args = [(chunk, config) for chunk in chunks]
# Загружать df внутри каждого worker
```

### Проблема 4: Passed: 0 во всех чанках
**Симптом:** Все воркеры показывают 0 passed
**Причина:** test_days слишком маленький (180 дней) → мало сделок → Sharpe=nan
**Решение:** Увеличить test_days до 360+

### Проблема 5: Один воркер имеет passes, остальные 0
**Симптом:** Worker 0: 136 passed, Workers 1-7: 0 passed
**Причина:** Комбинации не перемешаны, чанки содержат разные стратегии
**Решение:**
```python
import random
random.shuffle(combinations)
```

### Проблема 6: tqdm spam в логах
**Симптом:** Тысячи строк прогресс-баров
**Решение:** Добавить в `backtest_bt.py`:
```python
import os
os.environ['TQDM_DISABLE'] = '1'

class DummyTqdm:
    def __init__(self, iterable=None, *args, **kwargs):
        self.iterable = iterable or []
        self.disable = True
    def __iter__(self):
        return iter(self.iterable)
    # ... другие методы

import tqdm as tqdm_module
tqdm_module.tqdm = DummyTqdm
```

## 📈 Мониторинг

### Проверка прогресса
```bash
# Последние 20 строк с прогрессом
grep -E 'Tested:|Passed:' sber_8cores.log | tail -20

# Подсчитать общее количество протестированных
grep 'Tested:' sber_8cores.log | awk '{sum+=$2} END {print sum}'

# Проверить что все воркеры живы
ps aux | grep run_SBER_8cores | grep -v grep | wc -l
# Должно быть 9 (1 main + 8 workers)
```

### CPU использование
```bash
# Общая нагрузка
ps aux | grep run_SBER_8cores | grep -v grep | awk '{sum+=$3} END {print sum"%"}'

# На каждый воркер
ps aux | grep run_SBER_8cores | grep -v grep | awk '{print $3"% CPU"}'
```

### Лог-файл
```bash
# Follow в реальном времени
tail -f sber_8cores.log

# Только прогресс
tail -f sber_8cores.log | grep -E 'Tested:|Passed:|Chunk'

# Предупреждения
tail -f sber_8cores.log | grep -i 'warning\|error'
```

## 🎯 Результаты

### Файл результатов
```json
results_test/sber_8cores_results.json
```

Структура:
```json
[
  {
    "ticker": "SBER",
    "regime": "bull",
    "config": {
      "strategy": "ema_long",
      "fast": 10,
      "slow": 30,
      "tp": 0.04,
      "ts": 0.02
    },
    "result": {
      "total_trades": 12,
      "sharpe": 0.85,
      "win_rate": 0.58,
      "total_return": 0.152
    },
    "score": 0.742,
    "test_date": "2026-03-26T17:05:00"
  }
]
```

### ТОП-20 в логе
```
TOP-20 STRATEGIES:
1. ema_long
   Params: fast=10, slow=30, tp=0.040, ts=0.020
   Sharpe: 0.85
   Return: 15.20%
   Win Rate: 58.00%
   Trades: 12
   Regime: bull
   Score: 0.742
...
```

## 🔄 Масштабирование на 100 тикеров

### Адаптация для нескольких тикеров
```python
# Вместо одного SBER:
tickers = ['SBER', 'GAZP', 'LKOH', ...]  # 100 тикеров

# Разделить тикеры на группы по 8
ticker_groups = [tickers[i:i+8] for i in range(0, len(tickers), 8)]

# Каждая группа - отдельный запуск
for i, group in enumerate(ticker_groups):
    print(f"Group {i+1}/{len(ticker_groups)}: {group}")
    # Запустить run_GROUP_8cores_fork.py
```

### Прогноз времени
- 1 тикер (Вариант B): ~5 часов
- 100 тикеров / 8 ядер = 12.5 групп
- **Итого: ~60 часов** (2.5 дня)

Для ускорения:
1. Уменьшить train_days до 200 (Вариант A)
2. Увеличить количество ядер до 16+
3. Использовать несколько серверов

## ✅ Чеклист перед запуском

- [ ] `multiprocessing.set_start_method('fork')` добавлен
- [ ] Все импорты внутри worker функции
- [ ] DataFrame загружается в каждом worker
- [ ] `random.shuffle(combinations)` добавлен
- [ ] `ProcessPoolExecutor` используется (не threading!)
- [ ] tqdm отключён (DummyTqdm)
- [ ] Фильтры адекватны (test_days >= 360 для min_trades=10)
- [ ] Лог-файл очищён или переименован
- [ ] Достаточно дискового пространства для логов

## 📝 Полезные команды

```bash
# Убить все процессы
pkill -9 -f run_SBER_8cores

# Перезапустить
pkill -9 -f run_SBER_8cores; sleep 2; nohup python3 run_SBER_8cores_fork.py > sber_8cores.log 2>&1 &

# Подсчитать скорость (тестов/мин)
grep 'Tested:' sber_8cores.log | tail -2 | awk 'NR==1{t1=$2;tm1=$1} NR==2{t2=$2;tm2=$1} END{print (t2-t1)" tests in "tm2"-"tm1" = "(t2-t1)/2" / min"}'

# Найти лучшие стратегии
jq '[.[] | {score, strategy: .config.strategy, sharpe: .result.sharpe}] | sort_by(.score) | reverse | .[0:10]' results_test/sber_8cores_results.json
```

---

**Создан:** 2026-03-26
**Основан на:** run_SBER_8cores_fork.py
**Протестировано на:** macOS Python 3.14, backtesting.py 0.6.5
**Скорость:** 1,852 теста/сек (ночной запуск) / ~500 тестов/мин (Вариант B, качество)
