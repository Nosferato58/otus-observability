# GAP-2. Хранилище метрик

Продолжение [GAP-1](../GAP-1/README.md): к Prometheus 3.17.0 подключено
долговременное хранилище VictoriaMetrics 1.159.0 на той же VM.

## Схема

```
экспортеры -> Prometheus 127.0.0.1:9090
                  |  remote_write, добавляется site="prod"
                  v
              VictoriaMetrics 127.0.0.1:8428 (хранение 2 недели)
                  ^
                  |  HTTPS + basic auth
              nginx :8009 -> веб-интерфейс /vmui/
```

## Что сделано

| Требование | Как выполнено | Файл |
|---|---|---|
| Отдельное хранилище метрик | VictoriaMetrics, запись через `remote_write` | [prometheus.yml](prometheus/prometheus.yml) |
| Лейбл `site: prod` при записи | `global.external_labels` | [prometheus.yml](prometheus/prometheus.yml) |
| Metrics retention 2 weeks | `VM_retentionPeriod=2w` | [victoriametrics.env](victoriametrics/victoriametrics.env) |

VictoriaMetrics настраивается флагами. Здесь они заданы переменными окружения
(`-envflag.enable`), поэтому конфигурация лежит в отдельном файле, а
[сервис systemd](systemd/victoriametrics.service) его подключает.

`external_labels` добавляется только при отправке наружу, поэтому в самом
Prometheus лейбла `site` нет, а в VictoriaMetrics он есть у всех метрик.

VictoriaMetrics слушает только 127.0.0.1, веб-интерфейс открыт через nginx
по HTTPS с паролем: [victoriametrics-ui.conf](nginx/victoriametrics-ui.conf).

## Где лежат файлы на VM

| В репозитории | На VM |
|---|---|
| `prometheus/prometheus.yml` | `/etc/prometheus/` |
| `victoriametrics/victoriametrics.env` | `/etc/victoriametrics/` |
| `systemd/victoriametrics.service` | `/etc/systemd/system/` |
| `nginx/victoriametrics-ui.conf` | `/etc/nginx/conf.d/` |

## Проверка

| Запрос | Результат |
|---|---|
| `count(up{site="prod"})` в VictoriaMetrics | 7, то есть все цели |
| `count({site!="prod"})` в VictoriaMetrics | пусто, метрик без лейбла нет |
| `flag{name="retentionPeriod"}` в `/metrics` | `value="2w"` |
| `prometheus_remote_storage_samples_failed_total` в Prometheus | 0 |

## Скриншоты дашбордов

В [screenshots](screenshots) лежат скриншоты дашбордов Grafana из задания [GAP-4](../GAP-4/README.md):
условие того задания просит сохранить их в этой директории.
