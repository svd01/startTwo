# StartTwo - Инструкция по запуску

## 🎯 Цель
Максимальный перебор стратегий за 5 дней с созданием 50+ портфелей для реал-тайм тестирования.

## 📊 Архитектура

### Модульная основа:
```
optimization_system/
├── main.py                    # Главный скрипт (все 96 тикеров)
├── test_run.py                # Тест на 1 тикере
├── run_with_monitoring.py     # Автономный запуск со статусами
├── core/
│   ├── checkpoint.py          # Checkpoint система
│   ├── optimizer.py           # Optimizer с regime detection
│   └── backtest.py            # Backtest engine с early stopping
├── indicators/                # Все стратегии
│   ├── sma.py                 # SMA Crossover
│   ├── ema.py                 # EMA Crossover
│   ├── sma_ema_both.py        # Both Confirm
│   ├── rsi.py                 # RSI + комбо
│   ├── macd.py                # MACD Crossover
│   └── atr.py                 # ATR Adaptive
├── results/
│   ├── raw/                   # Сырые результаты
│   ├── top/                   # Топ по категориям
│   └── portfolios/            # 50+ портфелей
└── portfolios.py              # Создание портфелей
```

## 🚀 БЫСТРЫЙ ЗАПУСК

### 1. Тест на 1 тикере (5-10 минут)
```bash
cd /Users/svd/startTwo
python3 test_run.py
```

**Проверяет:**
- Модульную архитектуру
- Генерацию параметров
- Backtest с early stopping
- Сохранение результатов
- Multi-index таблицы

### 2. Полный запуск (12-20 часов)
```bash
cd /Users/svd/startTwo
python3 run_with_monitoring.py
```

**Особенности:**
- 4 ядра максимум
- Checkpoint после каждого тикера
- Автовосстановление после ошибок
- Статус каждые 20 минут

## 📈 СТРАТЕГИИ И ПАРАМЕТРЫ

### Стратегии (8 типов):
1. **EMA Crossover** - fast 3-30, slow 15-80
2. **SMA Crossover** - fast 5-30, slow 30-150
3. **SMA + EMA Both** - оба подтверждают
4. **RSI** - период 10-30
5. **RSI + EMA** - RSI + EMA trend filter
6. **RSI + SMA** - RSI + SMA trend filter
7. **MACD Crossover** - fast 10-15, slow 24-34
8. **ATR Adaptive** - ATR для SL

### Параметры:
- **TP**: 2%-8% (11 значений)
- **TS**: 1%-4% (7 значений)
- **Regimes**: bull, bear, ranging (auto-detected)
- **Минимум**: 6 стратегий на тикер (2 каждого режима)

## 🎯 РЕЗУЛЬТАТЫ

### Multi-index таблицы:
```
results/top/
├── top_overall.csv           # Топ-10 по score
├── by_ticker/                # Топ-10 для каждого тикера
│   ├── SBER.csv
│   ├── LKOH.csv
│   └── ...
├── by_strategy/              # Топ-10 для каждой стратегии
│   ├── ema_crossover.csv
│   ├── sma_crossover.csv
│   └── ...
└── by_regime/                # Топ-10 для каждого режима
    ├── bull.csv
    ├── bear.csv
    └── ranging.csv
```

### 50+ Портфелей:
```
20: by_ticker      - группировка по тикерам
20: by_strategy    - группировка по стратегиям
10: by_tp_sl       - группировка по TP/SL диапазонам
10+: by_regime      - группировка по режимам рынка (бонус)
```

## 🔍 МОНИТОРИНГ

### Статус приходит каждые 20 минут:
```
 STATUS REPORT - 2026-03-26 11:00
================================================================================
Process: 🟢 RUNNING
Progress: 24 completed, 0 failed
CPU: 85% | Memory: 45%

Recent logs:
[SBER] Completed in 245s: 15 results
[LKOH] Starting...
...
================================================================================
```

### Логи:
```bash
# Последние 100 строк
tail -100 logs/optimization_*.log

# Следить в реал-тайме
tail -f logs/optimization_*.log
```

## ⏱️ ВРЕМЯ

### Тест (1 тикер):
- Ожидание: 5-10 минут
- Результаты: 10-100 стратегий
- Проверка: архитектура работает

### Полный (96 тикеров):
- Ожидание: 12-20 часов
- Результаты: ~400-600 стратегий
- Портфели: 50+
- Таблицы: multi-index

## 📊 ПОСЛЕ ЗАВЕРШЕНИЯ

### Результаты:
```bash
# 1. Проверить результаты
cat results/summary/summary.json

# 2. Посмотреть топ
cat results/top/top_overall.csv

# 3. Посмотреть по тикеру
cat results/top/by_ticker/SBER.csv
```

### Запуск 50+ портфелей:
```bash
# Портфели сохранены в results/portfolios/portfolios.json
# Запуск в реал-тайм (будет добавлен)
```

## 🛠️ ОТЛАДКА

### Ошибки:

**Ошибка: No module named 'yaml'**
```bash
pip install pyyaml
```

**Ошибка: No data file**
```bash
# Проверить symbolic link
ls -la data/historical
```

**Ошибка: Process hangs**
```bash
# Проверить логи
tail -100 logs/*.log
# Перезапустить
python3 run_with_monitoring.py
```

## 📝 ЗАМЕЧАНИЯ

### Автономная работа:
- ✅ Checkpoint после каждого тикера
- ✅ Автовосстановление при ошибках
- ✅ Статус каждые 20 минут
- ✅ 4 ядра максимум

### Качество:
- ✅ Early stopping: WR < 50%, Sharpe < 0.9
- ✅ Level 0 filter: trades >= 15, Sharpe >= 0.8
- ✅ Multi-objective score: Sharpe 40%, Return 30%, WR 20%
- ✅ Regime detection: авто bull/bear/ranging

### Покрытие:
- ✅ 96 тикеров с >=250 дней данных 2024-2025
- ✅ 8 типов стратегий
- ✅ ~1M+ комбинаций на тикер
- ✅ Минимум 6 стратегий на тикер

## 🚀 СЛЕДУЮЩИЕ ШАГИ

### После теста:
1. Проверить логи
2. Посмотреть результаты
3. Убедиться что все работает

### После полного запуска:
1. Проанализировать top таблицы
2. Выбрать лучшие стратегии
3. Запустить 50+ портфелей в реал-тайм

---

*Создано: 2026-03-26*
*Версия: 2.0 - Точная Основа*
