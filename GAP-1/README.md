# GAP-1. Prometheus и exporters

VM на CentOS Stream 9. В качестве веб-приложения используется Zabbix 8.0:
он работает на nginx, php-fpm и PostgreSQL.

## Версии

| Компонент | Версия |
|---|---|
| Zabbix | 8.0.1 |
| nginx | 1.31.11 |
| PHP | 8.5.14 |
| PostgreSQL | 19.0 |
| Prometheus | 3.17.0 |

## Схема

```
Prometheus (127.0.0.1:9090)
   |  HTTPS + basic auth, раз в 5 секунд
   v
nginx :8443
   |- /node/metrics      -> node_exporter      127.0.0.1:9100
   |- /nginx/metrics     -> nginx-exporter     127.0.0.1:9113
   |- /php-fpm/metrics   -> php-fpm_exporter   127.0.0.1:9253
   |- /postgres/metrics  -> postgres_exporter  127.0.0.1:9187
   `- /blackbox/probe    -> blackbox_exporter  127.0.0.1:9115 -> https://zabbix.test/
```

## Что сделано

1. Установлен Zabbix с nginx, php-fpm и PostgreSQL. Сайт работает по HTTPS, с HTTP стоит редирект.
2. Установлены экспортеры для всех компонентов:

   | Что | Экспортер | Источник данных |
   |---|---|---|
   | VM | node_exporter 1.13.1 | /proc, /sys |
   | nginx | nginx-prometheus-exporter 1.5.5 | stub_status на 127.0.0.1:8008 |
   | php-fpm | php-fpm_exporter 2.2.0 | pm.status_path через unix-сокет |
   | PostgreSQL | postgres_exporter 0.21.1 | роль pg_monitor, вход через сокет без пароля |
   | Доступность сайта | blackbox_exporter 0.30.0 | HTTPS, код 200 и форма входа на странице |

3. Prometheus собирает метрики раз в 5 секунд: [prometheus.yml](prometheus/prometheus.yml).
4. Задание со звёздочкой: экспортеры слушают только 127.0.0.1, доступ к ним идёт через
   один порт 8443 с паролем и SSL: [exporters-gateway.conf](nginx/exporters-gateway.conf).
   Сертификат подписан собственным CA, Prometheus проверяет его через `ca_file`.

Пароли, ключи и сертификаты в репозиторий не включены.
Alertmanager не настраивался: в шагах этого задания его нет.

## Где лежат файлы на VM

| В репозитории | На VM |
|---|---|
| `prometheus/prometheus.yml` | `/etc/prometheus/` |
| `blackbox/blackbox.yml` | `/etc/blackbox_exporter/` |
| `nginx/*.conf` | `/etc/nginx/conf.d/` |
| `php-fpm/zz-status.conf` | `/etc/php-fpm.d/` |
| `systemd/*.service` | `/etc/systemd/system/` |

## Интерфейс Prometheus

Prometheus слушает только 127.0.0.1:9090. Интерфейс открыт через nginx на порту 9000
по HTTPS с отдельным паролем: [prometheus-ui.conf](nginx/prometheus-ui.conf).

## Проверка

- `up` = 1 для всех шести заданий
- `nginx_up`, `phpfpm_up`, `pg_up`, `probe_success` = 1
- запрос к шлюзу без пароля возвращает 401

## Ограничение

Метрики идут через тот же nginx, что обслуживает сайт. Если он упадёт,
`up` станет 0 у всех целей, кроме самого Prometheus.
