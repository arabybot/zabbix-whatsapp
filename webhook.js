// WhatsApp messages from Zabbix through ArabyBot. build.py puts this file inside the media type.

function cut(text, max) {
    if (text.length <= max) {
        return text;
    }
    var end = max - 1, last = text.charCodeAt(end - 1);

    return text.substring(0, last >= 0xD800 && last <= 0xDBFF ? end - 1 : end) + '\u2026';
}

// WhatsApp refuses line breaks, tabs and long runs of spaces inside a template's variable.
function oneLine(text) {
    return String(text).trim().replace(/\s*[\r\n]+\s*/g, '; ').replace(/\s+/g, ' ');
}

function filled(text) {
    return typeof text === 'string' && text.trim() !== '' && !/^\{\$[A-Z0-9_.]+\}$/.test(text.trim());
}

function check(params) {
    if (!filled(params.send_key)) {
        throw 'no send key. Set the global macro {$' + 'ARABYBOT.SEND_KEY} to the key from Developer tools in ArabyBot';
    }
    params.to = String(params.to).replace(/\D/g, '').replace(/^00/, '');
    if (params.to.length < 8) {
        throw 'the user\'s "Send to" must be a phone number with its country code, such as 201001234567';
    }
}

function message(params) {
    var body = {to: params.to};

    // Zabbix tries a failed alert again with the same parameters, so the same reference: ArabyBot never sends it twice.
    body.reference = 'zabbix-' + md5([params.event_id, params.event_value, params.event_update_status, params.sent_at,
        params.to, params.subject, params.message].join('\n'));
    if (filled(params.from)) {
        body.from = params.from.replace(/\D/g, '');
    }
    if (filled(params.template)) {
        body.template = params.template.trim();
        body.variables = [cut(oneLine(params.subject), 120), cut(oneLine(params.message) || '-', 600)];
        if (filled(params.template_language)) {
            body.language = params.template_language.trim();
        }
    } else {
        body.text = cut(params.subject.trim() + '\n\n' + params.message.trim(), 4000);
    }

    return body;
}

function send(params, body) {
    var request = new HttpRequest(), url = params.api_url.replace(/\/+$/, '') + '/messages/', answer, status, reason;

    if (filled(params.http_proxy)) {
        request.setProxy(params.http_proxy);
    }
    request.addHeader('Content-Type: application/json');
    request.addHeader('Authorization: Bearer ' + params.send_key.trim());
    answer = request.post(url + (body.template ? 'template' : 'text'), JSON.stringify(body));
    status = request.getStatus();
    if (status === 200) {
        return;
    }
    if (status === 202) {   // WhatsApp did not confirm in time: the message may have arrived, so it must not go again
        Zabbix.log(3, '[ArabyBot] not confirmed yet, not sent again: ' + body.reference);

        return;
    }
    try {
        answer = JSON.parse(answer);
        reason = answer.error_code + ': ' + answer.message_en;
    } catch (error) {
        reason = 'HTTP ' + status;
    }
    throw reason;
}

try {
    var params = JSON.parse(value);

    check(params);
    send(params, message(params));

    return 'OK';
} catch (error) {
    Zabbix.log(4, '[ArabyBot] ' + error);
    throw 'ArabyBot: ' + error;
}
