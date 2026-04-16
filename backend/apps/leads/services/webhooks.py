"""Webhook-Dispatcher: Sendet Events an registrierte Webhook-URLs."""
import hashlib
import hmac
import json
import logging

import requests

logger = logging.getLogger('apps.leads')

TIMEOUT = 5


def dispatch_webhook(event: str, payload: dict) -> None:
    """Sendet ein Event an alle aktiven Webhooks für diesen Event-Typ."""
    from apps.leads.models import Webhook, WebhookLog

    webhooks = Webhook.objects.filter(event=event, aktiv=True)
    for wh in webhooks:
        _send_webhook(wh, event, payload)


def _send_webhook(webhook, event: str, payload: dict) -> None:
    """Einzelnen Webhook-Call ausführen und loggen."""
    from apps.leads.models import WebhookLog

    headers = {
        'Content-Type': 'application/json',
        'X-Webhook-Event': event,
    }

    body = json.dumps(payload, default=str)

    # HMAC-Signatur wenn Secret gesetzt
    if webhook.secret:
        signature = hmac.new(
            webhook.secret.encode('utf-8'),
            body.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()
        headers['X-Webhook-Signature'] = f'sha256={signature}'

    status_code = None
    response_body = ''
    erfolg = False

    try:
        resp = requests.post(
            webhook.url,
            data=body,
            headers=headers,
            timeout=TIMEOUT,
        )
        status_code = resp.status_code
        response_body = resp.text[:2000]
        erfolg = 200 <= resp.status_code < 300
    except requests.RequestException as e:
        response_body = str(e)[:2000]
        logger.warning(f'Webhook fehlgeschlagen: {webhook.url} – {e}')

    WebhookLog.objects.create(
        webhook=webhook,
        event=event,
        payload=payload,
        status_code=status_code,
        response_body=response_body,
        erfolg=erfolg,
    )
