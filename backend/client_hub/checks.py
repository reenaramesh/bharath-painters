import ipaddress
import socket
from urllib.parse import urlsplit
from django.core.checks import Error, register
from django.db import DatabaseError


def _is_blocked_ip(ip) -> bool:
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def webhook_url_error(url: str, *, allow_http: bool = False) -> str:
    raw = str(url or "").strip()
    if not raw:
        return "Webhook URL is required."
    parts = urlsplit(raw)
    if parts.username or parts.password or parts.fragment:
        return "Webhook URL must not include credentials or fragments."
    if parts.scheme not in (("https", "http") if allow_http else ("https",)):
        return "Webhook URL must use HTTPS in production."
    host = (parts.hostname or "").strip().lower()
    if not host:
        return "Webhook URL must include a valid hostname."
    if not allow_http:
        if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
            return "Webhook URL cannot target localhost or internal hostnames."
        try:
            ip = ipaddress.ip_address(host)
            if _is_blocked_ip(ip):
                return "Webhook URL cannot target private or loopback IP addresses."
        except ValueError:
            pass
    return ""


def is_safe_webhook_target(url: str, *, allow_http: bool = False) -> bool:
    """Resolve hostname at delivery time to prevent DNS-rebinding SSRF."""
    if webhook_url_error(url, allow_http=allow_http):
        return False
    host = urlsplit(url).hostname
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return False
    if not infos:
        return False
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            return False
        if allow_http:
            if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
                return False
        elif _is_blocked_ip(ip):
            return False
    return True


@register("security", deploy=True)
def client_hub_webhook_check(app_configs, **kwargs):
    from .models import ClientWebhookEndpoint
    errors = []
    try:
        endpoints = ClientWebhookEndpoint.objects.filter(is_active=True).only("id", "url")
        for endpoint in endpoints:
            reason = webhook_url_error(endpoint.url, allow_http=False)
            if reason:
                errors.append(Error(
                    f"Active client_hub webhook #{endpoint.pk} has an unsafe URL: {reason}",
                    hint="Use a public HTTPS endpoint without internal IPs or credentials.",
                    id="client_hub.E001",
                ))
    except DatabaseError:
        return []
    return errors
