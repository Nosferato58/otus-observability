# GAP-3. Настройка алертинга

Продолжение [GAP-2](../GAP-2/README.md): добавлены правила алертов и Alertmanager 0.35.1
с маршрутизацией по severity.

## Схема

```
Prometheus (правила) -> Alertmanager 127.0.0.1:9093
                            |- severity=critical -> Telegram-бот Zabbix KVN crit
                            `- severity=warning  -> Telegram-бот Zabbix KVN info (без звука)
```

## Что сделано

1. Установлен Alertmanager, Prometheus отправляет в него алерты:
   [prometheus.yml](prometheus/prometheus.yml).
2. Созданы 11 правил с severity `critical` и `warning`:
   [alerts.yml](prometheus/rules/alerts.yml).
3. Алерты с разным severity уходят в разные чаты через разных ботов:
   [alertmanager.yml](alertmanager/alertmanager.yml).

| Severity | Алерты |
|---|---|
| critical | SiteDown, PostgresDown, PhpFpmDown, TargetDown, DiskSpaceLow (меньше 5%) |
| warning | DiskSpaceLow (меньше 15%), HighCpuLoad, LowMemory, PostgresConnectionsHigh, CertificateExpiresSoon, RemoteWriteFailing |

Дополнительно:

- если по той же проблеме уже есть critical, warning не отправляется (`inhibit_rules`);
- после восстановления приходит сообщение «РЕШЕНО»;
- алерт без подходящего severity не теряется, а попадает к получателю по умолчанию.

Токены ботов и id чата лежат на VM в отдельных файлах (`bot_token_file`, `chat_id_file`),
в репозитории их нет.

## Где лежат файлы на VM

| В репозитории | На VM |
|---|---|
| `alertmanager/alertmanager.yml` | `/etc/alertmanager/` |
| `prometheus/prometheus.yml` | `/etc/prometheus/` |
| `prometheus/rules/alerts.yml` | `/etc/prometheus/rules/` |
| `systemd/*.service` | `/etc/systemd/system/` |
| `nginx/prometheus-ui.conf` | `/etc/nginx/conf.d/` |

## Проверка

| Действие | Результат |
|---|---|
| Остановлен PostgreSQL | от бота crit пришли PostgresDown и SiteDown, после запуска «РЕШЕНО» |
| Загружен процессор | от бота info пришёл HighCpuLoad, после снятия нагрузки «РЕШЕНО» |
