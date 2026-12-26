# GAP-4. Дашборды в Grafana

Продолжение [GAP-3](../GAP-3/README.md): на VM с Prometheus установлена Grafana 13.4.1.
Источники данных, папки, дашборды и алерт создаются из файлов при запуске (provisioning).

## Что сделано

| Требование | Где |
|---|---|
| Папки `infra` и `app` | [dashboards.yml](grafana/provisioning/dashboards/dashboards.yml) |
| Дашборд по инфраструктуре: CPU, RAM, сеть, диски | `infra` / [Инфраструктура: обзор](grafana/dashboards/infra/infra-overview.json) |
| Дашборд по приложению: доступность компонентов, время ответа, nginx, php-fpm, PostgreSQL | `app` / [Zabbix: состояние приложения](grafana/dashboards/app/app-zabbix.json) |
| ⭐ DrillDown: из обзора по клику на инстанс открываются подробности | `infra` / [Инфраструктура: инстанс](grafana/dashboards/infra/infra-node.json) |
| ⭐ Алерт о недоступности компонента | [alerting.yml](grafana/provisioning/alerting/alerting.yml) |

Источники данных: Prometheus и долговременное хранилище VictoriaMetrics из GAP-2,
на дашборде между ними можно переключаться: [datasources.yml](grafana/provisioning/datasources/datasources.yml).

Алерт проверяет сайт, nginx, php-fpm, PostgreSQL и VM. Если компонент не отвечает минуту
или его метрики пропали, Grafana отправляет сообщение в Telegram.

Grafana слушает только 127.0.0.1:3000 и открыта через nginx по HTTPS на `/grafana/`:
[prometheus-ui.conf](nginx/prometheus-ui.conf).

## Где лежат файлы на VM

| В репозитории | На VM |
|---|---|
| `grafana/provisioning/` | `/etc/grafana/provisioning/` |
| `grafana/dashboards/` | `/var/lib/grafana/dashboards/` |
| `systemd/grafana-override.conf` | `/etc/systemd/system/grafana-server.service.d/override.conf` |
| `nginx/prometheus-ui.conf` | `/etc/nginx/conf.d/` |

Пароль администратора и токен бота лежат на VM в `/etc/grafana/secrets.env`, в репозитории их нет.
