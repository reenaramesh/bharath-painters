"""Lightweight SSRF-safe HMAC webhook notifier for pricing & listing cache refreshes."""

import json
import logging
import time
import requests
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from .checks import is_safe_webhook_target
from .crypto import decrypt_secret, sign_payload
from .models import ClientWebhookEndpoint, ClientWorkspace

logger = logging.getLogger(__name__)


def _deliver(endpoint_id: int, event_name: str, payload: dict):
    endpoint = ClientWebhookEndpoint.objects.filter(pk=endpoint_id, is_active=True).first()
    if not endpoint or not is_safe_webhook_target(endpoint.url, allow_http=settings.DEBUG):
        return
    secret = decrypt_secret(endpoint.secret_ciphertext)
    raw = json.dumps({"event": event_name, "data": payload}, separators=(",", ":")).encode("utf-8")
    ts = str(int(time.time()))
    headers = {
        "Content-Type": "application/json",
        "X-Bharath-Event": event_name,
        "X-Bharath-Timestamp": ts,
    }
    if secret:
        headers["X-Bharath-Signature"] = sign_payload(secret, ts, raw)
    try:
        resp = requests.post(
            endpoint.url,
            data=raw,
            headers=headers,
            timeout=(1.5, 3),
            allow_redirects=False,
        )
        ClientWebhookEndpoint.objects.filter(pk=endpoint.pk).update(
            last_status_code=resp.status_code,
            last_delivered_at=timezone.now(),
        )
        if resp.is_redirect:
            logger.warning(
                "client_hub_webhook_redirect_blocked endpoint_id=%s event=%s status=%s",
                endpoint.pk,
                event_name,
                resp.status_code,
            )
    except requests.RequestException:
        logger.warning("client_hub_webhook_failed endpoint_id=%s event=%s", endpoint.pk, event_name)


def schedule_client_webhooks(client: ClientWorkspace, event_name: str, payload: dict):
    """Queue webhooks on transaction commit; never breaks the saving request."""
    endpoints = list(
        ClientWebhookEndpoint.objects.filter(client=client, is_active=True).values_list("id", "events")
    )
    matched = [eid for eid, events in endpoints if not events or event_name in events]
    if not matched:
        return
    for eid in matched:
        transaction.on_commit(lambda _eid=eid: _deliver(_eid, event_name, payload))
