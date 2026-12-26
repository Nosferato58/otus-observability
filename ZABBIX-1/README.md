# ZABBIX-1. LLD и оповещения Zabbix

Zabbix 8.0 сам находит метрики `otus_important_metrics[...]`, создаёт для них элементы данных,
триггеры и графики и отправляет уведомления в Telegram.

## Как это работает

```
otus_metrics.sh <- Zabbix agent 2 (UserParameter) <- Zabbix server
                                                       |- LLD: какие метрики есть
                                                       |- триггер: значение >= 95
                                                       `- действие -> Telegram-канал
```

1. [otus_metrics.sh](scripts/otus_metrics.sh) отдаёт список метрик в формате LLD и случайное
   значение от 0 до 100 для каждой.
2. [otus_metrics.conf](agent/otus_metrics.conf) подключает скрипт к агенту.
3. [Шаблон](template/otus_important_metrics.yaml) содержит правило обнаружения (раз в минуту)
   и прототипы: элемент данных (раз в 30 секунд), триггер `last(...)>=95` и график.
4. [setup_zabbix.py](scripts/setup_zabbix.py) через API создаёт шаблон, привязывает его к хосту,
   настраивает Telegram, действие для уведомлений и дашборд.

Чтобы добавить метрику, достаточно дописать её имя в `METRICS` в скрипте: в течение минуты
Zabbix сам создаст элемент данных, триггер и график.

Токен бота и пароль Zabbix в репозитории не хранятся.

## Результат

### Графики метрик за час и история проблем

![Графики метрик](screenshots/1-metrics-dashboard.png)

### Триггеры, созданные правилом обнаружения

![Триггеры](screenshots/2-lld-triggers.png)

### Уведомления в Telegram

Канал с уведомлениями: https://t.me/fera_zbx

![Уведомления](screenshots/3-telegram.png)
