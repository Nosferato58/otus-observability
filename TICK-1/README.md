# TICK-1. Установка и настройка TICK-стека

Мониторинг Zabbix (nginx, php-fpm, PostgreSQL) на VM с CentOS Stream 9 с помощью TICK-стека.

| Компонент | Версия | Роль |
|---|---|---|
| Telegraf | 1.41.0 | собирает метрики |
| InfluxDB | 1.13.2 | хранит их 14 дней |
| Chronograf | 1.11.9 | показывает дашборд |
| Kapacitor | 1.8.9 | проверяет правила и шлёт алерты |

InfluxDB взята последняя из ветки 1.x: Chronograf и Kapacitor рассчитаны на неё.

## Схема

```
VM, nginx, php-fpm, PostgreSQL, сайт, лог nginx
        |
     Telegraf -> InfluxDB 127.0.0.1:8086 -> Chronograf 127.0.0.1:8888 -> nginx :9000/chronograf/
                      |
                      `-> Kapacitor 127.0.0.1:9092 -> Telegram
```

## Что собирает Telegraf

| Что | Плагин |
|---|---|
| CPU, память, swap, диски, сеть, процессы | cpu, mem, swap, disk, diskio, net, system, processes |
| Состояние сервисов nginx, php-fpm, PostgreSQL, Zabbix server | systemd_units |
| nginx | nginx (stub_status) |
| php-fpm | phpfpm (через unix-сокет) |
| PostgreSQL | postgresql (роль pg_monitor, вход через сокет) |
| Доступность и время ответа сайта | http_response |
| Коды ответов из лога nginx | tail + grok, без адресов посетителей и страниц |

Настройки: [telegraf.conf](telegraf/telegraf.conf).

## Алерты Kapacitor

| Требование | Правило | Условие |
|---|---|---|
| Чрезмерное потребление ресурсов | [cpu.tick](kapacitor/tasks/cpu.tick) | больше 80% / 95% в среднем за 2 минуты |
| | [memory.tick](kapacitor/tasks/memory.tick) | больше 80% / 90% в среднем за 2 минуты |
| | [disk.tick](kapacitor/tasks/disk.tick) | раздел занят больше чем на 85% / 95% |
| Падение компонентов | [components.tick](kapacitor/tasks/components.tick) | сервис остановлен или упал |
| | [site.tick](kapacitor/tasks/site.tick) | сайт не открылся 2 раза подряд |
| Ошибки 5xx | [http_5xx.tick](kapacitor/tasks/http_5xx.tick) | от 1 / от 10 ответов 5xx за минуту |

Через дробь указаны пороги WARNING и CRITICAL. Уведомления приходят в Telegram только при смене состояния.

## Дашборд

[Zabbix: сводка](chronograf/zabbix-overview.json): загрузка CPU, память, диск, время ответа, состояние
сервисов, ответы nginx по кодам, сеть, php-fpm и PostgreSQL.

## Где лежат файлы на VM

| В репозитории | На VM |
|---|---|
| `telegraf/telegraf.conf` | `/etc/telegraf/` |
| `influxdb/influxdb.conf` | `/etc/influxdb/` |
| `kapacitor/kapacitor.conf` | `/etc/kapacitor/` |
| `chronograf/chronograf.env.example` | `/etc/default/chronograf` |
| `php-fpm/zz-status.conf` | `/etc/php-fpm.d/` |
| `nginx/prometheus-ui.conf` | `/etc/nginx/conf.d/` |

Пароли и токен бота лежат на VM в `/etc/default/`, в репозитории их нет.

## Результат

Для проверки php-fpm был остановлен на 2 минуты.

### Дашборд в Chronograf

На графике «Состояние сервисов» видно остановку php-fpm с 16:45 до 16:47.

![Дашборд](screenshots/1-chronograf-dashboard.png)

### Алерты Kapacitor в Telegram

Сработали правила на падение компонента, недоступность сайта и ответы 5xx, после запуска пришло «решено».

![Алерты](screenshots/2-telegram-alerts.png)
