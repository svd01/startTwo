# 🎯 ОПТИМИЗАЦИОННАЯ ФРЕЙМВОРК СТРАТЕГИЙ 2.0

**На основе анализа 35,000+ сделок + 100 тикеров MOEX**

---

## 📊 ИСХОДНЫЕ ДАННЫЕ: 100tbank.csv

**Ключевые метрики тикеров:**
- `ticker` - тикер MOEX
- `last_price` - текущая цена
- `csv_volatility_30d` - волатильность (важно!)
- `avg_daily_volume_rub` - ликвидность
- `csv_avg_close` - средняя цена
- `csv_min_close`, `csv_max_close` - диапазон
- `sector` - сектор (диверсификация)

---

## 🚀 ГЕНЕРАЦИЯ СТРАТЕГИЙ (МАКСИМУМ ВАРИАНТОВ)

### 1. ТИПЫ СТРАТЕГИЙ

#### A. MOVING AVERAGE (15 вариантов)
```python
# EMA пары
ema_periods = [
    (3, 12),   # ✅ ЛУЧШАЯ (79.34% Win Rate)
    (5, 20),   # ❌ Слабая
    (8, 21),   # Стандарт
    (12, 26),  # MACD-стиль
    (20, 50),  # Долгосрочная
]

# SMA пары
sma_periods = [
    (5, 15),   # Базовая
    (10, 30),  # Средняя
    (15, 60),  # Длинная
]

# Комбо
combo_periods = [
    (3, 12, 26),  # Triple EMA
    (5, 10, 20),  # Triple SMA
]
```

#### B. MOMENTUM (8 вариантов)
```python
momentum_strategies = [
    ('RSI', 14, 30, 70),      # Классический
    ('RSI', 14, 25, 75),      # Агрессивный
    ('MACD', 12, 26, 9),      # Стандарт
    ('STOCH', 14, 20, 80),    # Стохастик
    ('BB', 20, 2.0),          # Bollinger Bands
    ('ADX', 14, 20),          # Trend strength
    ('MOM', 10, 0.02),        # Momentum rate
    ('CCI', 20, -100, 100),   # Commodity Channel
]
```

#### C. PRICE ACTION (6 вариантов)
```python
price_action_strategies = [
    ('BREAKOUT', 20, 0.02),   # Пробой 20-дневного максимума
    ('REVERSAL', 5, 0.015),   # Разворот на 5-дневном минимуме
    ('PIVOT', 'daily'),       # Pivot points
    ('SUPPORT', 0.01),        # Отскок от поддержки
    ('RESISTANCE', 0.01),     # Пробой сопротивления
    ('GAP', 0.005),           # Gap trading
]
```

#### D. VOLATILITY (5 вариантов)
```python
volatility_strategies = [
    ('ATR', 14, 1.5),         # ATR breakout
    ('VOLATILITY_BREAKOUT', 20, 1.2),
    ('MEAN_REVERSION', 20, 2.0),
    ('STRADDLE', 0.02),
    ('STRANGLE', 0.03),
]
```

**ИТОГО: ~34 базовых стратегии × комбинации = 200+ вариантов**

---

## ⚙️ ПАРАМЕТРЫ ТОРГОВЛИ

### 1. РАЗМЕР ПОЗИЦИИ (на основе ликвидности)
```python
def get_position_size(ticker_data):
    volume_rub = ticker_data['avg_daily_volume_rub']

    if volume_rub > 10_000_000_000:  # SBER, ROSN, GAZP
        return {'min': 100, 'optimal': 200, 'max': 500}
    elif volume_rub > 1_000_000_000:  # Ликвидные 2-й эшелон
        return {'min': 50, 'optimal': 100, 'max': 200}
    elif volume_rub > 100_000_000:   # Средняя ликвидность
        return {'min': 20, 'optimal': 50, 'max': 100}
    else:  # Мало ликвидные
        return {'min': 10, 'optimal': 20, 'max': 50}
```

### 2. STOP LOSS / TAKE PROFIT (адаптивные)
```python
def get_sl_tp(volatility_30d):
    vol = volatility_30d

    if vol < 0.10:  # Низкая волатильность
        return {'sl': 0.03, 'tp': 0.08}  # 3% / 8%
    elif vol < 0.20:  # Средняя
        return {'sl': 0.05, 'tp': 0.12}  # 5% / 12% ✅ ОПТИМУМ
    elif vol < 0.30:  # Высокая
        return {'sl': 0.07, 'tp': 0.15}  # 7% / 15%
    else:  # Экстремальная
        return {'sl': 0.10, 'tp': 0.20}  # 10% / 20%
```

### 3. LONG vs SHORT BIAS
```python
# Из инсайтов: Long в 1.9x прибыльнее
DIRECTION_BIAS = {
    'LOW_VOLATILITY': {'long': 0.80, 'short': 0.20},  # 80% Long
    'MEDIUM_VOLATILITY': {'long': 0.70, 'short': 0.30},
    'HIGH_VOLATILITY': {'long': 0.60, 'short': 0.40},  # More shorts
    'TRENDING': {'long': 0.85, 'short': 0.15},  # Strong trend
}
```

### 4. ЧАСТОТА СДЕЛОК (с учетом комиссий)
```python
# Комиссия 0.03% съедает прибыль при высокой частоте
FREQUENCY_TIERS = {
    'HIGH_FREQUENCY': 20,   # Каждые 20 секунд (только скальпинг)
    'MEDIUM_FREQUENCY': 60,  # Каждую минуту
    'LOW_FREQUENCY': 300,    # Каждые 5 минут ✅ РЕКОМЕНДОВАНО
    'SWING': 1800,           # Каждые 30 минут (внутридень)
}
```

---

## 🎯 УСЛОВИЯ ФИЛЬТРАЦИИ (PASSED STRATEGIES)

### ЭТАП 1: Базовая фильтрация
```python
def basic_filter(strategy_results):
    """
    Минимальные условия для прохождения
    """
    return {
        'min_trades': 20,           # Минимум 20 сделок
        'win_rate_min': 0.45,       # Win Rate >= 45%
        'max_drawdown': 0.15,       # Max просадка 15%
        'sharpe_ratio': 0.5,        # Sharpe >= 0.5
        'profit_factor': 1.2,       # Profit/Loss >= 1.2
    }
```

### ЭТАП 2: Корреляционная фильтрация
```python
def correlation_filter(strategy_results):
    """
    На основе инсайтов: Win Rate = главный предиктор (0.694 корреляция)
    """
    return {
        'win_rate_priority': 0.694,     # Вес Win Rate
        'pnl_per_trade_min': 2.0,       # Средний PnL >= 2₽
        'consecutive_wins': 2,           # Минимум 2 победы подряд
        'max_consecutive_losses': 3,     # Максимум 3 поражения подряд
    }
```

### ЭТАП 3: Risk-Adjusted фильтрация
```python
def risk_adjusted_filter(strategy_results):
    """
    Скорректировано на риск
    """
    return {
        'sortino_ratio': 0.8,           # Sortino >= 0.8
        'calmar_ratio': 0.5,            # Calmar >= 0.5
        'max_loss_per_trade': 0.05,     # Max убыток 5% на сделку
        'avg_win_loss_ratio': 1.5,      # Win/Loss >= 1.5
    }
```

### ЭТАП 4: Статистическая значимость
```python
def statistical_significance(strategy_results):
    """
    Достаточно данных для выводов
    """
    return {
        'min_sample_size': 50,          # Минимум 50 сделок
        'confidence_interval': 0.95,    # 95% confidence
        't_statistic': 2.0,             # T-test >= 2.0
        'p_value': 0.05,                # P-value <= 0.05
    }
```

---

## 🏆 ИТОГОВЫЙ ВЫБОР ЛУЧШИХ (FINAL SELECTION)

### КРИТЕРИИ РАНЖИРОВАНИЯ
```python
def final_scoring(strategy):
    """
    Итоговый скор от 0 до 100
    """
    score = 0

    # 1. Win Rate (вес 30%) - главный предиктор!
    score += min(strategy['win_rate'] * 30, 30)

    # 2. Profit Factor (вес 20%)
    score += min(strategy['profit_factor'] * 10, 20)

    # 3. Average PnL per trade (вес 15%)
    score += min(strategy['avg_pnl'] / 10, 15)

    # 4. Max Drawdown (вес 15%) - чем меньше, тем лучше
    score += max((1 - strategy['max_drawdown']) * 15, 0)

    # 5. Consistency (вес 10%) - consecutive wins
    score += min(strategy['consecutive_wins'] * 2, 10)

    # 6. Volatility-adjusted (вес 10%)
    score += min(strategy['sharpe'] * 5, 10)

    return score
```

### TOP-TIER КВАЛИФИКАЦИЯ
```python
def get_tier_classification(score, metrics):
    """
    Классификация стратегий
    """
    if score >= 80 and metrics['win_rate'] >= 0.75:
        return 'S-TIER'  # Элитные, сразу в продакшн

    elif score >= 70 and metrics['win_rate'] >= 0.70:
        return 'A-TIER'  # Отличные, продакшн

    elif score >= 60 and metrics['win_rate'] >= 0.60:
        return 'B-TIER'  # Хорошие, тестировать

    elif score >= 50 and metrics['win_rate'] >= 0.50:
        return 'C-TIER'  # Средние, оптимизировать

    else:
        return 'D-TIER'  # Слабые, отбросить
```

---

## 🔬 СПЕЦИАЛЬНЫЕ УСЛОВИЯ

### 1. СЕКТОРНАЯ ДИВЕРСИФИКАЦИЯ
```python
# Не более 20% стратегий на один сектор
SECTOR_LIMITS = {
    'Finance': 0.20,     # Макс 20%
    'Oil & Gas': 0.20,
    'Technology': 0.15,
    'Retail': 0.15,
    'Other': 0.30,
}
```

### 2. ВОЛАТИЛЬНОСТЬ ФИЛЬТР
```python
# Избегать экстремальной волатильности
VOLATILITY_FILTER = {
    'min': 0.05,   # Минимум 5% волатильности (иначе нет движения)
    'max': 0.40,   # Максимум 40% (иначе слишком рискованно)
}
```

### 3. ЛИКВИДНОСТЬ ФИЛЬТР
```python
# Минимальный оборот для входа
LIQUIDITY_FILTER = {
    'min_daily_volume_rub': 50_000_000,  # Минимум 50M₽ в день
    'min_trades_per_day': 100,           # Минимум 100 сделок
}
```

### 4. MOMENTUM CONFIRMATION
```python
# Только если подтверждено трендом
def momentum_confirmation(prices):
    """
    Подтверждение momentum
    """
    short_ma = prices.rolling(5).mean()
    long_ma = prices.rolling(20).mean()

    if short_ma.iloc[-1] > long_ma.iloc[-1]:
        return 'UPTREND'  # Предпочтительно Long
    else:
        return 'DOWNTREND'  # Осторожнее
```

---

## 📋 ИТОГОВЫЙ ЧЕК-ЛИСТ ДЛЯ ПРОДАКШНА

### ✅ S-TIER СТРАТЕГИИ
- [ ] Win Rate >= 75%
- [ ] Profit Factor >= 2.0
- [ ] Avg PnL per trade >= 5₽
- [ ] Max Drawdown <= 5%
- [ ] Sharpe Ratio >= 1.5
- [ ] Min 50 прибыльных сделок
- [ ] Работает на 10+ тикерах
- [ ] Стабильна 3+ дня

### ✅ A-TIER СТРАТЕГИИ
- [ ] Win Rate >= 70%
- [ ] Profit Factor >= 1.5
- [ ] Avg PnL per trade >= 3₽
- [ ] Max Drawdown <= 8%
- [ ] Sharpe Ratio >= 1.0
- [ ] Min 30 прибыльных сделок
- [ ] Работает на 7+ тикерах
- [ ] Стабильна 2+ дня

### ✅ B-TIER СТРАТЕГИИ
- [ ] Win Rate >= 60%
- [ ] Profit Factor >= 1.3
- [ ] Avg PnL per trade >= 2₽
- [ ] Max Drawdown <= 10%
- [ ] Sharpe Ratio >= 0.8
- [ ] Min 20 прибыльных сделок
- [ ] Работает на 5+ тикерах

---

## 🚀 РЕКОМЕНДАЦИИ ДЛЯ ЗАПУСКА

### ФАЗА 1: ТЕСТИРОВАНИЕ (1 день)
```python
# Запустить ТОП-20 стратегий на 50 портфелях
TEST_CONFIG = {
    'strategies': top_20_strategies,
    'tickers': top_50_liquid_tickers,
    'position_size': 'adaptive',
    'frequency': 'LOW_FREQUENCY',  # Каждые 5 минут
    'duration': '1 day',
    'target': 'Win Rate > 70%'
}
```

### ФАЗА 2: ОПТИМИЗАЦИЯ (2-3 дня)
```python
# Отобрать ТОП-5 из Фазы 1
# Протестировать на всех 100 тикерах
OPTIMIZE_CONFIG = {
    'strategies': top_5_strategies,
    'tickers': all_100_tickers,
    'position_size': 'optimized',
    'frequency': 'MEDIUM_FREQUENCY',
    'duration': '3 days',
}
```

### ФАЗА 3: ПРОДАКШН (постоянно)
```python
# ТОП-3 стратегии на всех тикерах
PROD_CONFIG = {
    'strategies': top_3_strategies,
    'tickers': all_100_tickers,
    'position_size': 'risk_adjusted',
    'frequency': 'adaptive',  # Меняется в зависимости от рынка
}
```

---

## 💡 КЛЮЧЕВЫЕ ИНСАЙТЫ ДЛЯ ПРИМЕНЕНИЯ

1. **Win Rate = ВСЁ**. Корреляция 0.694 с прибылью.
2. **EMA_3_12** - лучшая базовая стратегия.
3. **Long bias** - 70% BUY, 30% SELL.
4. **50+ акций** - оптимальный размер позиции.
5. **SL 5%, TP 12%** - лучший Risk-Reward (2.4:1).
6. **Momentum** - увеличивать после 3 побед.
7. **Избегать высоких частот** - комиссии съедают прибыль.
8. **Волатильность** - адаптировать SL/TP под волатильность.
9. **Ликвидность** - только ликвидные тикеры (>50M₽/день).
10. **Секторная диверсификация** - не более 20% на сектор.

---

**ИТОГО: Генерация 200+ стратегий → Фильтрация по 10+ критериям → Выбор ТОП-20 → Тестирование → Продакшн** 🎯
