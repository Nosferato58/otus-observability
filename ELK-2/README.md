# ELK-2. Преобразование логов: Logstash и Vector

Продолжение [ELK-1](../ELK-1/README.md): Filebeat отправляет сырые строки, а разбирает их
сначала Logstash 9.6.0 (grok), затем Vector 0.64.0 (VRL). Стенд на той же одной VM.

## Схема

```
nginx, php-fpm, PostgreSQL -> Filebeat -> порт 5044 -+-> Logstash (grok) -> logstash-*  -> Kibana
                              без разбора            `-> Vector (VRL)    -> vector-*    -> Kibana
```

Vector понимает протокол Beats, поэтому при замене Logstash на Vector
[конфиг Filebeat](filebeat/filebeat.yml) не меняется: одновременно работает только один из них.

## Что сделано

| Требование | Где |
|---|---|
| Filebeat шлёт сырые данные | [filebeat.yml](filebeat/filebeat.yml) |
| Logstash с разбором через grok | [main.conf](logstash/pipelines/main.conf) |
| Vector с таким же разбором на VRL | [vector.yaml](vector/vector.yaml) |
| ⭐ Dead Letter Queue | [logstash.yml](logstash/logstash.yml), [dlq.conf](logstash/pipelines/dlq.conf) |
| ⭐ ILM при отправке из Logstash | блок `output` в [main.conf](logstash/pipelines/main.conf), политики в [setup.sh](elasticsearch/setup.sh) |

## Какие поля получаются

| Лог | Поля |
|---|---|
| nginx access | адрес, метод, URL, код ответа, размер, браузер |
| nginx error | уровень, процесс, номер соединения, текст ошибки |
| php-fpm access | метод, код ответа, время в мс, память в МБ, адрес страницы |
| php-fpm error | уровень, текст |
| PostgreSQL | уровень, процесс, текст, длительность медленных запросов |

Строки, которые не подошли под шаблон, не теряются: Logstash ставит метку `_grokparsefailure`,
Vector `_vrl_parse_failure`.

## Dead Letter Queue

Если Elasticsearch не принял событие, например из-за неподходящего типа поля, Logstash кладёт его
в очередь на диске. Второй конвейер читает её и записывает исходное событие и причину отказа
в индекс `logstash-dlq-*`.

## ILM

Logstash пишет в алиасы `logstash-nginx`, `logstash-php-fpm` и `logstash-postgresql`. Индекс сменяется
раз в день и удаляется после смены через 30 дней (nginx, PostgreSQL) или 14 дней (php-fpm).

Пароли лежат на VM в `/etc/sysconfig/logstash` и `/etc/default/vector`, в репозитории их нет.
