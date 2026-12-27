#!/usr/bin/env bash
# Создаёт пользователя для Beats, политики хранения (ILM) и шаблоны индексов.
# Перед запуском: export ELASTIC_PASSWORD=... BEATS_PASSWORD=...
set -euo pipefail
: "${ELASTIC_PASSWORD:?}" "${BEATS_PASSWORD:?}"
ES=${ES:-https://localhost:9200}
CA=${CA:-/etc/elasticsearch/certs/http_ca.crt}

put() { # путь, JSON
  printf '%-40s ' "$1"
  curl -sS --fail-with-body --cacert "$CA" -K <(printf 'user = "elastic:%s"\n' "$ELASTIC_PASSWORD") \
    -X PUT "$ES/$1" -H 'Content-Type: application/json' -d "$2"
  echo
}

put _security/role/beats '{
  "cluster": ["monitor", "manage_ilm", "manage_index_templates", "manage_pipeline"],
  "indices": [{"names": ["filebeat-*", "metricbeat-*", "heartbeat-*"], "privileges": ["all"]}]}'
put _security/user/beats '{"password": "'"$BEATS_PASSWORD"'", "roles": ["beats", "kibana_admin"]}'

# nginx и PostgreSQL хранятся 30 дней, php-fpm 14 дней
for pair in nginx:30d postgresql:30d php-fpm:14d; do
  name=filebeat-${pair%%:*}
  days=${pair##*:}
  put "_ilm/policy/$name" '{"policy": {"phases": {
    "hot": {"actions": {"rollover": {"max_age": "1d", "max_primary_shard_size": "5gb"}}},
    "delete": {"min_age": "'"$days"'", "actions": {"delete": {}}}}}}'
  put "_index_template/$name" '{
    "index_patterns": ["'"$name"'*"], "data_stream": {}, "priority": 300,
    "composed_of": ["ecs@mappings"],
    "template": {
      "settings": {"index.lifecycle.name": "'"$name"'", "index.number_of_replicas": 0},
      "mappings": {"properties": {"fields": {"properties": {"log_type": {"type": "keyword"}}}}}}}'
done

# метрики и проверки доступности: 14 дней, чтобы не заполнить диск
for name in metricbeat heartbeat; do
  put "_ilm/policy/$name" '{"policy": {"phases": {
    "hot": {"actions": {"rollover": {"max_age": "1d", "max_primary_shard_size": "5gb"}}},
    "delete": {"min_age": "14d", "actions": {"delete": {}}}}}}'
done
