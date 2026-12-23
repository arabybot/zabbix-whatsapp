"""A real Zabbix raises a problem and resolves it; a stand-in for ArabyBot's API records what arrives.

The first answer is a 503, so Zabbix has to try again: the second try must carry the same reference as the first.
"""
import http.server
import json
import pathlib
import sys
import threading
import time
import urllib.request

ZABBIX = "http://127.0.0.1:8080/api_jsonrpc.php"
MOCK = "http://host.docker.internal:8099/api/v1"
YAML = pathlib.Path(__file__).resolve().parent.parent / "media_whatsapp_arabybot.yaml"
got = []


class ArabyBot(http.server.BaseHTTPRequestHandler):
    answers = [
        (503, {"success": False, "error_code": "TRY_AGAIN", "message_en": "Try again shortly."}),
        (200, {"success": True, "id": 1, "status": "accepted"}),
        (202, {"success": False, "error_code": "UNCERTAIN", "id": 2}),
    ]

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        got.append((self.path, self.headers["Authorization"], body))
        print("ArabyBot got", self.path, json.dumps(body, ensure_ascii=False), flush=True)
        status, answer = self.answers[min(len(got), len(self.answers)) - 1]
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(answer).encode())

    def log_message(self, *_):
        pass


token = None


def zabbix(method, params):
    headers = {"Content-Type": "application/json-rpc"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    with urllib.request.urlopen(urllib.request.Request(ZABBIX, data, headers), timeout=30) as answer:
        answer = json.load(answer)
    if "error" in answer:
        raise RuntimeError("%s: %s" % (method, answer["error"]))
    return answer["result"]


def until(what, ready, seconds=180):
    end = time.time() + seconds
    while time.time() < end:
        try:
            result = ready()
            if result:
                return result
        except (OSError, ValueError, RuntimeError) as error:
            what = "%s (%s)" % (what.split(" (")[0], error)
        time.sleep(3)
    sys.exit("Gave up waiting for " + what)


threading.Thread(target=http.server.ThreadingHTTPServer(("0.0.0.0", 8099), ArabyBot).serve_forever, daemon=True).start()
print("Zabbix", until("Zabbix", lambda: zabbix("apiinfo.version", [])))
token = until("the first sign-in", lambda: zabbix("user.login", {"username": "Admin", "password": "zabbix"}))

rules = {"mediaTypes": {"createMissing": True, "updateExisting": True}}
zabbix("configuration.import", {"format": "yaml", "rules": rules, "source": YAML.read_text(encoding="utf-8")})
media = zabbix("mediatype.get", {"filter": {"name": "WhatsApp (ArabyBot)"}, "output": "extend"})[0]
parameters = [dict(p, value=MOCK) if p["name"] == "api_url" else p for p in media["parameters"]]
zabbix("mediatype.update", {"mediatypeid": media["mediatypeid"], "status": 0, "attempt_interval": "5s", "parameters": parameters})
zabbix("usermacro.createglobal", {"macro": "{$ARABYBOT.SEND_KEY}", "value": "abk_test", "type": 1})
me = zabbix("user.get", {"filter": {"username": "Admin"}, "output": ["userid"]})[0]["userid"]
zabbix("user.update", {"userid": me, "medias": [{"mediatypeid": media["mediatypeid"], "sendto": "+20 100 123 4567"}]})

group = zabbix("hostgroup.create", {"name": "Shops"})["groupids"][0]
host = zabbix("host.create", {"host": "web1", "name": "Web shop", "groups": [{"groupid": group}]})["hostids"][0]
item = zabbix("item.create", {
    "hostid": host, "name": "Down", "key_": "down", "type": 2, "value_type": 3,
    "trapper_hosts": "0.0.0.0/0,::/0",  # Zabbix 8.0 takes values from nobody unless they are named
})["itemids"][0]
zabbix("trigger.create", {"description": "The shop does not answer", "expression": "last(/web1/down)=1", "priority": 4})
tell = [{"operationtype": 0, "opmessage": {"default_msg": 1, "mediatypeid": media["mediatypeid"]}, "opmessage_usr": [{"userid": me}]}]
zabbix("action.create", {
    "name": "WhatsApp", "eventsource": 0, "esc_period": "1h", "operations": tell, "recovery_operations": tell,
    "filter": {"evaltype": 0, "conditions": [{"conditiontype": 0, "operator": 0, "value": group}]},
})
time.sleep(25)  # the server reads new settings every ten seconds


def push(value):
    answer = zabbix("history.push", [{"itemid": item, "value": value}])
    if answer["response"] != "success" or answer["data"][0].get("error"):
        raise RuntimeError(answer)
    return True


until("the item", lambda: push(1))
until("the problem's two tries", lambda: len(got) >= 2)
until("the item", lambda: push(0))
until("the recovery", lambda: len(got) >= 3)
time.sleep(12)  # an unconfirmed message must not come again

first, again, recovery = got
assert len(got) == 3, got
assert first == again, "the second try is not the same message"
path, key, body = first
assert path == "/api/v1/messages/template" and key == "Bearer abk_test", first
assert body["to"] == "201001234567" and body["template"] == "server_alert" and body["language"] == "en", body
assert body["variables"][0] == "Problem: The shop does not answer", body
assert body["variables"][1].startswith("Host: Web shop; Severity: High; Value: 1; Since "), body
assert recovery[2]["variables"][0].startswith("Resolved in ") and recovery[2]["reference"] != body["reference"], recovery
assert "{" not in json.dumps([b["variables"] for _, _, b in got]), "a macro was not filled"
print("All good.")
