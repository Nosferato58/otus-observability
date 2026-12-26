#!/bin/bash
# Генератор метрик для Zabbix.
#   otus_metrics.sh discovery       список метрик в формате LLD
#   otus_metrics.sh value metric1   случайное значение от 0 до 100
# Чтобы Zabbix нашёл новую метрику, достаточно добавить её в список.
METRICS="metric1 metric2 metric3"

case "$1" in
  discovery)
    sep=""
    printf '['
    for m in $METRICS; do
      printf '%s{"{#METRIC}":"%s"}' "$sep" "$m"
      sep=","
    done
    printf ']\n'
    ;;
  value)
    for m in $METRICS; do
      if [ "$m" = "$2" ]; then
        echo $((RANDOM % 101))
        exit 0
      fi
    done
    echo "ZBX_NOTSUPPORTED: неизвестная метрика $2"
    ;;
  *)
    echo "Использование: $0 discovery | value <метрика>" >&2
    exit 1
    ;;
esac
