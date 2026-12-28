#!/usr/bin/env bash
# Права, политики хранения и шаблоны для данных из Logstash и Vector.
# Перед запуском: source /root/elastic.env
set -euo pipefail
: "${ELASTIC_PASSWORD:?}"
ES=${ES:-https://localhost:9200}
CA=${CA:-/etc/elasticsearch/certs/http_ca.crt}

put() { # путь, JSON
  printf '%-40s ' "$1"
  curl -sS --fail-with-body --cacert "$CA" -K <(printf 'user = "elastic:%s"\n' "$ELASTIC_PASSWORD") \
    -X PUT "$ES/$1" -H 'Content-Type: application/json' -d "$2"
  echo
}

# тот же пользователь beats, добавлены индексы logstash-* и vector-*
put _security/role/beats '{
  "cluster": ["monitor", "manage_ilm", "manage_index_templates", "manage_pipeline"],
  "indices": [{"names": ["filebeat-*", "metricbeat-*", "heartbeat-*", "logstash-*", "vector-*"], "privileges": ["all"]}]}'

MAPPINGS='{"properties": {
  "fields": {"properties": {"log_type": {"type": "keyword"}, "dataset": {"type": "keyword"}}},
  "http": {"properties": {"response": {"properties": {"status_code": {"type": "long"}, "body": {"properties": {"bytes": {"type": "long"}}}}}}}}}'

# nginx и PostgreSQL хранятся 30 дней, php-fpm 14 дней
for pair in nginx:30d postgresql:30d php-fpm:14d; do
  type=${pair%%:*}
  days=${pair##*:}
  # Logstash: обычные индексы, запись через алиас, новый индекс создаёт ILM
  put "_ilm/policy/logstash-$type" '{"policy": {"phases": {
    "hot": {"actions": {"rollover": {"max_age": "1d", "max_primary_shard_size": "5gb"}}},
    "delete": {"min_age": "'"$days"'", "actions": {"delete": {}}}}}}'
  put "_index_template/logstash-$type" '{
    "index_patterns": ["logstash-'"$type"'-*"], "priority": 300, "composed_of": ["ecs@mappings"],
    "template": {"settings": {"index.number_of_replicas": 0,
      "index.lifecycle.name": "logstash-'"$type"'", "index.lifecycle.rollover_alias": "logstash-'"$type"'"},
      "mappings": '"$MAPPINGS"'}}'
  # Vector: потоки данных с той же политикой
  put "_index_template/vector-$type" '{
    "index_patterns": ["vector-'"$type"'"], "data_stream": {}, "priority": 300, "composed_of": ["ecs@mappings"],
    "template": {"settings": {"index.number_of_replicas": 0, "index.lifecycle.name": "logstash-'"$type"'"},
      "mappings": '"$MAPPINGS"'}}'
done
put _index_template/logstash-dlq '{
  "index_patterns": ["logstash-dlq-*"], "priority": 300, "composed_of": ["ecs@mappings"],
  "template": {"settings": {"index.number_of_replicas": 0}}}'
