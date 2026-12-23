# WhatsApp alerts for Zabbix

[![Tests](https://github.com/arabybot/zabbix-whatsapp/actions/workflows/tests.yml/badge.svg)](https://github.com/arabybot/zabbix-whatsapp/actions/workflows/tests.yml)

A webhook media type that sends Zabbix problems, recoveries and updates to WhatsApp from your own business number. It goes through [ArabyBot](https://arabybot.com/integrations/zabbix?lang=en) and Meta's official WhatsApp Business API, so there is no phone to keep connected and nothing to install beside Zabbix.

- Zabbix **7.0, 7.4 and 8.0**. Every change is tested on a running Zabbix of each version.
- **No alert twice.** When a send fails for a moment Zabbix tries again, and ArabyBot recognises the same message.
- The send key stays in a secret macro.

What arrives:

> Server alert: Problem: The shop does not answer
> Details: Host: Web shop; Severity: High; Value: 1; Since 03:12:40 on 2026.12.23

## Set it up

**1. In ArabyBot.** Connect your WhatsApp number, then create a send key under *Developer tools*. It starts with `abk_`. ArabyBot is a paid service; Meta charges template messages by the recipient's country.

**2. The template.** WhatsApp delivers a business message at any hour only when it uses a template Meta approved. Create one named `server_alert` in the *utility* category, with two variables:

> Server alert: {{1}}
> Details: {{2}}
> Sent by your monitoring system.

**3. In Zabbix.**

1. *Administration → Macros*: add `{$ARABYBOT.SEND_KEY}` with your key, as **Secret text**.
2. *Alerts → Media types → Import*: choose [`media_whatsapp_arabybot.yaml`](media_whatsapp_arabybot.yaml).
3. Open **WhatsApp (ArabyBot)** and enable it. Change `template` and `template_language` if yours are different.
4. *Users → Users → Media*: add it to each person on call. **Send to** is the phone with its country code, such as `201001234567`.
5. Press **Test** in the media type's row, or raise a test problem.

Your trigger actions need no change when they already use the default message.

## Parameters

| Parameter | What it is |
|---|---|
| `send_key` | The ArabyBot send key. Leave it on `{$ARABYBOT.SEND_KEY}`. |
| `template` | The name of the approved template. Empty sends a free text, which WhatsApp delivers only within 24 hours of that person's last message to your number. |
| `template_language` | The template's language, such as `en` or `ar`. |
| `from` | The number to send from, when your account has more than one. |
| `http_proxy` | A proxy for the Zabbix server, when it needs one. |
| `api_url`, `event_id`, `event_value`, `event_update_status`, `sent_at`, `subject`, `message`, `to` | Leave them as they are. |

The messages are under *Message templates* in the media type: write them in your language. The subject fills `{{1}}` and the message fills `{{2}}`, on one line because WhatsApp refuses line breaks there.

## When a message does not arrive

*Reports → Action log* shows the reason:

| Error | What to do |
|---|---|
| `INVALID_KEY` | The key in the macro is wrong or was revoked. |
| `no send key` | The macro `{$ARABYBOT.SEND_KEY}` does not exist or is empty. |
| `"Send to" must be a phone number` | Write the phone with its country code, digits only. |
| Another code | It is described in the [send API guide](https://arabybot.com/guides/whatsapp-send-api-reference?lang=en). |

Your Zabbix server must be able to open `https://app.arabybot.com`.

## Files

`webhook.js` is the script and `media.yaml` the rest of the media type; `python3 build.py` puts them together. `tests/e2e.py` raises and resolves a real problem in Zabbix and checks what is sent.

Also from ArabyBot: [Prometheus Alertmanager and Grafana alerts on WhatsApp](https://github.com/arabybot/arabybot-go#alerts-on-whatsapp), and [Checkmk notifications on WhatsApp](https://github.com/arabybot/checkmk-whatsapp).

<div dir="rtl">

## بالعربي

نوع وسائط جاهز لنظام Zabbix يرسل تنبيهات السيرفرات على واتساب من رقم شركتك الرسمي عن طريق عربي بوت: المشكلة حين تبدأ، والتحديثات، ورسالة حين تنتهي. يعمل مع الإصدارات 7.0 و7.4 و8.0.

الشرح بالعربي: https://arabybot.com/integrations/zabbix

</div>

## License

MIT. Questions: support@arabybot.com
