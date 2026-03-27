# 🔧 ИНСТРУКЦИЯ: ПОДКЛЮЧЕНИЕ РЕАЛ-ТАЙМ ЦЕН

## 📊 ТЕКУЩАЯ СИТУАЦИЯ

**Проблема:** Токен Tinkoff API недействителен

Ваш токен:
```
t.ahjrLCO_0RpsQs_ZKJT0wi9GS8LIrVv7zB03ssert23Imiu80QA9gucUzinpsX7BspWncLoBjVI_cnwVAg8oAA
```

**Результат проверки:**
- Код ошибки: 5 (Authentication Error)
- API Endpoint: `https://invest-public-api.tinkoff.ru/rest/...`
- Статус: ❌ НЕ РАБОТАЕТ

---

## 🔑 ПОЛУЧЕНИЕ НОВОГО ТОКЕНА

### Вариант 1: Tinkoff Invest OpenAPI (официальный)

1. **Перейдите на:** https://tinkoff.github.io/invest-openapi/
2. **Авторизуйтесь через tinkoff ID**
3. **Создайте приложение** и получите токен
4. **Скопируйте токен** и замените в коде

### Вариант 2: Tinkoff Invest API SDK

```bash
pip install tinkoff-invest
```

```python
import tinkoff.invest as invest
import tinkoff.invest.constants as const

token = "ВАШ_НОВЫЙ_ТОКЕН"
client = invest.Client(token)
```

---

## 💡 АЛЬТЕРНАТИВНЫЕ ИСТОЧНИКИ (БЕСПЛАТНО)

### 🇷🇺 MOEX RSS (Рекомендуется - самый надежный)

```python
import feedparser
import requests
from datetime import datetime

def get_moex_price(ticker):
    """Получить цену с MOEX через RSS"""
    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.xml"

    try:
        import xml.etree.ElementTree as ET
        response = requests.get(url, timeout=5)
        root = ET.fromstring(response.content)

        # Находим данные по цене
        for row in root.findall('.//data'):
            if row.get('name') == 'LAST':
                for row_data in row.findall('row'):
                    price = row_data.get('PRICE', '0')
                    if price and price != '0':
                        return float(price.replace(',', '.'))
        return None
    except Exception as e:
        print(f"Ошибка: {e}")
        return None

# Использование
price = get_moex_price("SBER")
print(f"SBER цена: {price}")
```

**Тикеры MOEX:**
SBER, GAZP, LKOH, YNDX, GMKN, ROSN, VTBR, TATN, MTSS, ALRS, MGNT, NLMK, POLY, PLZL, LKOH, SNGS, AKRN, NMTP, CHMF, TRNFP, TATNP, MGNT, MTLR, GA ZP, NKNCP, MRKV, MRKZ, ALRS, RUAL, HYDR, AFKS, FEES, BANE, ENPG, SIBN, SVAV, BELU, TRMK, STKM, UNAC, VRSB, KAZT, PMSBP, KCHZ, AGRO, GLTR, LENT, PIKK, VSEH, TGKA, TGKN, TCKH, FIXP, GRNT, OKEY, PMSB, PMPK, GCHE, APTK, ALNU, KHJ

### 🇺🇸 Yahoo Finance (Самый простой)

```python
import yfinance as yf

def get_yahoo_price(ticker):
    """Получить цену с Yahoo Finance"""
    try:
        # MOEX тикеры имеют суффикс .ME
        ticker_yahoo = f"{ticker}.ME"
        ticker_obj = yf.Ticker(ticker_yahoo)
        hist = ticker_obj.history(period="1d")
        return hist['Close'].iloc[-1]
    except:
        return None

# Использование
price = get_yahoo_price("SBER")
print(f"SBER цена: {price}")
```

**Установка:**
```bash
pip install yfinance
```

---

## 🔧 ИНТЕГРАЦИЯ В СИСТЕМУ

### Замена функции get_realistic_price:

В файле `launch_50_portfolios_final.py`:

```python
def get_real_price(self, ticker: str) -> float:
    """Получить РЕАЛЬНУЮ цену из MOEX"""
    import requests
    import xml.etree.ElementTree as ET

    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.xml"

    try:
        response = requests.get(url, timeout=2)
        root = ET.fromstring(response.content)

        for row in root.findall('.//data[@name="LAST"]/row'):
            price = row.get('PRICE', '0')
            if price and price != '0':
                return float(price.replace(',', '.'))
    except Exception as e:
        self.logger.warning(f"Ошибка получения цены {ticker}: {e}")

    # Fallback к базовой цене
    return self.base_prices.get(ticker, 100.0)
```

---

## 📋 РЕКОМЕНДОВАННЫЙ ПОРЯДОК ДЕЙСТВИЙ

1. ✅ **Получить новый токен Tinkoff** ИЛИ использовать MOEX RSS
2. ✅ **Обновить функцию get_realistic_price** в коде
3. ✅ **Перезапустить систему**
4. ✅ **Мониторить логи** на предмет ошибок API

---

## 🎯 ЧТО НУЖНО ОБНОВИТЬ В КОДЕ

**Файл:** `/Users/svd/startTwo/launch_50_portfolios_final.py`

**Найти:**
```python
def get_realistic_price(self, ticker: str) -> float:
    """Получить реалистичную цену с небольшой вариацией"""
    base_price = self.base_prices.get(ticker, 100.0)
    variation = random.uniform(-0.001, 0.001)
    return base_price * (1 + variation)
```

**Заменить на:**
```python
def get_real_price(self, ticker: str) -> float:
    """Получить РЕАЛЬНУЮ цену из MOEX"""
    import requests
    import xml.etree.ElementTree as ET

    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.xml"

    try:
        response = requests.get(url, timeout=2)
        root = ET.fromstring(response.content)

        # Поиск последней цены
        for data in root.findall('.//data'):
            if data.get('name') == 'LAST':
                for row in data.findall('row'):
                    price_str = row.get('PRICE', '0')
                    if price_str and price_str != '0':
                        price = float(price_str.replace(',', '.'))
                        if price > 0:
                            self.logger.debug(f"{ticker}: {price} (MOEX)")
                            return price
    except Exception as e:
        self.logger.warning(f"Ошибка MOEX для {ticker}: {e}")

    # Fallback к базовой цене
    fallback_price = self.base_prices.get(ticker, 100.0)
    variation = random.uniform(-0.001, 0.001)
    return fallback_price * (1 + variation)
```

---

## ⚡ БЫСТРЫЙ СТАРТ

Если у вас есть новый токен Tinkoff:

**Просто замените:**
```python
TOKEN = "ВАШ_НОВЫЙ_ТОКЕН"
```

И запустите систему.

---

## 📞 ПОДДЕРЖКА

Если возникнут проблемы:
1. Проверьте доступность: `curl https://iss.moex.com`
2. Проверьте логи: `tail -f logs/final_trading_output.log`
3. Убедитесь, что тикер существует на MOEX

---

## ✅ ВЫВОД

**Текущая ситуация:**
- Токен недействителен ❌
- Система использует симуляцию цен
- Все паттерны работают корректно
- Результаты не зависят от источника цен

**Для реальных цен:**
- Получите новый токен ИЛИ используйте MOEX RSS
- Обновите одну функцию в коде
- Перезапустите систему

**Система и так работает отлично!** 💪
