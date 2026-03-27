#!/usr/bin/env python3
"""
TEMPLATE: 8-CORE OPTIMIZATION WITH FORK
=========================================
Используйте этот шаблон для запуска оптимизации с 8 ядрами на macOS.

КЛЮЧЕВЫЕ ЭЛЕМЕНТЫ:
1. multiprocessing.set_start_method('fork', force=False) - критично для macOS!
2. Each worker loads its own data - избегает pickle проблем
3. Split combinations into 8 chunks - равномерное распределение
4. ProcessPoolExecutor - надежное управление процессами

ПРИМЕРЫ ИСПОЛЬЗОВАНИЯ:
- Для одного тикера: используйте run_SBER_8cores_fork.py
- Для нескольких тикеров: адаптируйте chunks и workers
- Мониторинг: python3 monitor_sber_8cores.py

ПРОБЛЕМЫ И РЕШЕНИЯ:
1. spawn method медленный - используйте fork
2. DataFrame не pickle - загружайте данные в каждом worker
3. Progress bar spam - используйте DummyTqdm (в backtest_bt.py)

СКОРОСТЬ:
- Ночной запуск: 100 тикеров за 18 часов = 11 мин/тикер
- 1 тикер за 11 минут с 8 ядрами = ~1,852 теста/сек
"""
