#!/bin/bash
# Автономный мониторинг 8-ядерной оптимизации
LOG="sber_8cores.log"
MONITOR_LOG="autonomous_monitor.log"

log_msg() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$MONITOR_LOG"
}

check_workers() {
    # Проверка что процессы живы
    local count=$(ps aux | grep run_SBER_8cores | grep -v grep | wc -l)
    if [ "$count" -lt 9 ]; then
        log_msg "WARNING: Only $count processes (expected 9)"
        return 1
    fi
    return 0
}

check_progress() {
    # Проверка что лог обновляется
    local last_update=$(stat -f "%Sm" -t "%s" "$LOG")
    local now=$(date +%s)
    local diff=$((now - last_update))
    
    if [ "$diff" -gt 300 ]; then  # 5 минут без обновлений
        log_msg "WARNING: Log not updated for ${diff}s"
        return 1
    fi
    return 0
}

get_progress() {
    # Получить последний прогресс
    local last_line=$(grep -E 'Tested:' "$LOG" | tail -1)
    echo "$last_line"
}

log_msg "=== Monitor started ==="

while true; do
    if check_workers && check_progress; then
        local progress=$(get_progress)
        log_msg "OK: $progress"
    else
        log_msg "ERROR: Workers stuck or died!"
        # Попытка перезапуска
        log_msg "Attempting restart..."
        pkill -9 -f run_SBER_8cores
        sleep 5
        # Перезапуск будет вручную или следующим скриптом
    fi
    
    sleep 300  # 5 минут
done
