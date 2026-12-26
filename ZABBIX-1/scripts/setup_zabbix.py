#!/usr/bin/env python3
"""Настраивает Zabbix 8.0 через API: шаблон с LLD, триггеры, графики, дашборд и отправку в Telegram.

Повторный запуск обновляет то, что уже создано. Пароль и токен в файл не записываются.
"""
import getpass
import json
import os
import sys
import urllib.request

URL = os.environ.get("ZBX_URL", "https://zabbix.test/api_jsonrpc.php")
USER = os.environ.get("ZBX_USER", "Admin")
HOST = os.environ.get("ZBX_HOST", "Zabbix server")
TOKEN_FILE = os.environ.get("TG_TOKEN_FILE", "/etc/alertmanager/token_warning")
TEMPLATE = "OTUS important metrics"
auth = None


def api(method, params):
    headers = {"Content-Type": "application/json-rpc"}
    if auth:
        headers["Authorization"] = "Bearer " + auth
    body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    with urllib.request.urlopen(urllib.request.Request(URL, body, headers), timeout=60) as r:
        answer = json.load(r)
    if "error" in answer:
        sys.exit(f"Ошибка {method}: {answer['error']['message']} {answer['error']['data']}")
    return answer["result"]


def save(obj, find, data, key, fixed=()):
    """Создаёт объект или обновляет найденный. fixed: поля, которые можно задать только при создании."""
    found = api(obj + ".get", {"output": [key], **find})
    if found:
        data = {k: v for k, v in data.items() if k not in fixed}
        api(obj + ".update", {key: found[0][key], **data})
        return found[0][key]
    return api(obj + ".create", data)[key + "s"][0]


chat = sys.argv[1] if len(sys.argv) > 1 else input("Telegram-канал (например @my_channel): ").strip()
token = open(TOKEN_FILE).read().strip()
auth = api("user.login", {"username": USER, "password": os.environ.get("ZBX_PASSWORD") or getpass.getpass(f"Пароль {USER} в Zabbix: ")})
try:
    hosts = api("host.get", {"output": ["hostid"], "filter": {"host": HOST}, "selectParentTemplates": ["templateid"]})
    if not hosts:
        sys.exit(f"Хост {HOST} не найден")
    host = hosts[0]

    # Шаблон и правило обнаружения
    group = save("templategroup", {"filter": {"name": "Templates/OTUS"}}, {"name": "Templates/OTUS"}, "groupid")
    tpl = save("template", {"filter": {"host": TEMPLATE}}, {"host": TEMPLATE, "groups": [{"groupid": group}]}, "templateid")
    rule = save("discoveryrule", {"templateids": tpl, "filter": {"key_": "otus_important_metrics.discovery"}}, {
        "name": "Обнаружение important metrics", "key_": "otus_important_metrics.discovery",
        "hostid": tpl, "type": 0, "delay": "1m",
    }, "itemid", ("hostid",))
    item = save("itemprototype", {"discoveryids": rule, "filter": {"key_": "otus_important_metrics[{#METRIC}]"}}, {
        "name": "OTUS {#METRIC}", "key_": "otus_important_metrics[{#METRIC}]",
        "hostid": tpl, "ruleid": rule, "type": 0, "value_type": 3, "delay": "30s", "history": "7d",
        "tags": [{"tag": "component", "value": "otus"}],
    }, "itemid", ("hostid", "ruleid"))
    save("triggerprototype", {"discoveryids": rule}, {
        "description": "{#METRIC}: значение {ITEM.LASTVALUE1} (порог 95)",
        "expression": f"last(/{TEMPLATE}/otus_important_metrics[{{#METRIC}}])>=95",
        "priority": 4, "tags": [{"tag": "component", "value": "otus"}],
    }, "triggerid")
    save("graphprototype", {"discoveryids": rule}, {
        "name": "OTUS {#METRIC}", "width": 900, "height": 200, "ymin_type": 1, "yaxismin": 0, "ymax_type": 1, "yaxismax": 100,
        "gitems": [{"itemid": item, "color": "1E88E5", "drawtype": 0}],
    }, "graphid")
    if tpl not in [t["templateid"] for t in host["parentTemplates"]]:
        api("host.massadd", {"hosts": [{"hostid": host["hostid"]}], "templates": [{"templateid": tpl}]})

    # Telegram: способ оповещения, получатель и действие
    media = api("mediatype.get", {"output": ["mediatypeid", "parameters"], "filter": {"name": "Telegram"}})
    if not media:
        sys.exit("Способ оповещения Telegram не найден")
    params = {p["name"]: p["value"] for p in media[0]["parameters"]}
    params.update(api_token=token, api_parse_mode="", api_chat_id="{ALERT.SENDTO}")
    mt = media[0]["mediatypeid"]
    api("mediatype.update", {"mediatypeid": mt, "status": 0, "parameters": [{"name": k, "value": v} for k, v in params.items()]})
    user = api("user.get", {"output": ["userid"], "filter": {"username": USER}, "selectMedias": "extend"})[0]
    medias = [{k: m[k] for k in ("mediatypeid", "sendto", "active", "severity", "period")} for m in user["medias"] if m["mediatypeid"] != mt]
    medias.append({"mediatypeid": mt, "sendto": chat, "active": 0, "severity": 63, "period": "1-7,00:00-24:00"})
    api("user.update", {"userid": user["userid"], "medias": medias})

    def message(subject, text):
        return [{"operationtype": 0, "opmessage": {"default_msg": 0, "mediatypeid": mt, "subject": subject, "message": text},
                 "opmessage_usr": [{"userid": user["userid"]}]}]
    save("action", {"filter": {"name": "OTUS: уведомления в Telegram"}}, {
        "name": "OTUS: уведомления в Telegram", "eventsource": 0, "status": 0, "esc_period": "1h",
        "filter": {"evaltype": 0, "conditions": [{"conditiontype": 26, "operator": 0, "value2": "component", "value": "otus"}]},
        "operations": message("🔴 {EVENT.NAME}", "Хост: {HOST.NAME}\nМетрика: {ITEM.KEY1}\nВремя: {EVENT.DATE} {EVENT.TIME}"),
        "recovery_operations": message("🟢 Решено: {EVENT.NAME}", "Хост: {HOST.NAME}\nМетрика: {ITEM.KEY1}\nТекущее значение: {ITEM.LASTVALUE1}"),
    }, "actionid", ("eventsource",))

    # Дашборд: все метрики на одном графике и список проблем
    def field(name, value, kind=1):
        return {"type": kind, "name": name, "value": value}
    save("dashboard", {"filter": {"name": "OTUS important metrics"}}, {
        "name": "OTUS important metrics", "pages": [{"widgets": [
            {"type": "svggraph", "name": "Все метрики", "x": 0, "y": 0, "width": 72, "height": 8, "fields": [
                field("ds.0.hosts.0", HOST), field("ds.0.items.0", "OTUS metric*"), field("ds.0.color", "1E88E5"),
                field("lefty_min", "0"), field("lefty_max", "100"), field("righty", 0, 0), field("reference", "OTUSA")]},
            {"type": "problems", "name": "Проблемы", "x": 0, "y": 8, "width": 72, "height": 6, "fields": [
                field("tags.0.tag", "component"), field("tags.0.operator", 1, 0), field("tags.0.value", "otus"),
                field("show", 2, 0), field("reference", "OTUSB")]},
        ]}],
    }, "dashboardid")

    export = api("configuration.export", {"format": "yaml", "options": {"templates": [tpl]}})
    out = os.environ.get("EXPORT_FILE", "/root/otus_template.yaml")
    with open(out, "w") as f:
        f.write(export)
    print(f"Готово. Шаблон «{TEMPLATE}» привязан к хосту «{HOST}», уведомления идут в {chat}")
    print(f"Экспорт шаблона: {out}")
finally:
    api("user.logout", [])
