# ELK-1. Отправка данных с помощью Beats

Логи и метрики Zabbix (nginx, php-fpm, PostgreSQL) собираются в Elasticsearch 9.6.0
и просматриваются в Kibana.

Стенд собран на одной VM: Elasticsearch, Kibana и Heartbeat работают там же, где Zabbix.
В задании для них предусмотрена вторая VM. Чтобы разнести их, достаточно заменить `localhost`
на адрес второй VM в `output.elasticsearch.hosts` и открыть на ней порт 9200.

## Схема

```
логи nginx, php-fpm, PostgreSQL -> Filebeat   -.
метрики VM, nginx, PostgreSQL   -> Metricbeat -+-> Elasticsearch localhost:9200 -> Kibana -> nginx :9000/kibana/
сайт и порт 5432                -> Heartbeat  -'
```

## Что сделано

| Требование | Где |
|---|---|
| Filebeat: логи nginx, php-fpm и PostgreSQL | [filebeat.yml](filebeat/filebeat.yml) |
| Metricbeat: метрики VM, nginx и PostgreSQL | [metricbeat.yml](metricbeat/metricbeat.yml), [modules.d](metricbeat/modules.d) |
| Heartbeat: сайт и порт базы данных | [heartbeat.yml](heartbeat/heartbeat.yml) |
| ⭐ ILM: nginx и PostgreSQL 30 дней, php-fpm 14 дней | [setup.sh](elasticsearch/setup.sh) |
| ⭐ dissect: access-лог nginx в JSON | [filebeat.yml](filebeat/filebeat.yml), вход `nginx-access` |

Каждый тип логов пишется в свой поток данных (`filebeat-nginx`, `filebeat-php-fpm`,
`filebeat-postgresql`), поэтому у каждого своя политика хранения. Индекс сменяется раз в день
и удаляется через 30 или 14 дней после смены.

dissect превращает строку access-лога в поля:

```
127.0.0.1 - - [27/Dec/2026:16:41:27 +0300] "GET /index.php HTTP/1.1" 200 5123 "-" "curl" "-"
```

```json
{
  "source.address": "127.0.0.1",
  "http.request.method": "GET",
  "url.original": "/index.php",
  "http.version": "1.1",
  "http.response.status_code": 200,
  "http.response.body.bytes": 5123,
  "user_agent.original": "curl"
}
```

Соединения с Elasticsearch зашифрованы, доступ по паролю. Beats работают под отдельным
пользователем с правами только на свои индексы. Пароли хранятся в keystore, в репозитории их нет.

## Результат

### Логи nginx: access-лог разобран на поля через dissect

![nginx](screenshots/1-nginx-dissect.png)

### Логи php-fpm и PostgreSQL

![php-fpm и PostgreSQL](screenshots/2-php-fpm-postgresql.png)

### Heartbeat: сайт и порт базы доступны

![Heartbeat](screenshots/3-heartbeat.png)

### Metricbeat: метрики VM

![Metricbeat](screenshots/4-metricbeat.png)

### ILM: логи php-fpm хранятся 14 дней

Для nginx и PostgreSQL в [setup.sh](elasticsearch/setup.sh) задано 30 дней.

![ILM](screenshots/5-ilm-php-fpm.png)
