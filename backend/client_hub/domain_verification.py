"""Domain normalization and SSRF-safe ownership verification for client workspaces."""

import ipaddress
import re
import secrets
from html.parser import HTMLParser
from urllib.parse import urlsplit

import requests

from .checks import is_safe_webhook_target

VERIFY_TOKEN_PREFIX = "bharath-verify="
VERIFY_WELL_KNOWN_PATH = "/.well-known/bharath-verify.txt"
VERIFY_META_NAME = "bharath-site-verification"
MAX_WELL_KNOWN_BYTES = 1024
MAX_META_HTML_BYTES = 65536
REQUEST_TIMEOUT_SECONDS = 4

_DOMAIN_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def generate_verification_token() -> str:
    return f"{VERIFY_TOKEN_PREFIX}{secrets.token_hex(16)}"


def normalize_public_domain(raw: str) -> tuple[str, str]:
    """Return (normalized_host, error_message). Rejects IPs, localhost, wildcards, and ports."""
    value = str(raw or "").strip()
    if not value:
        return "", "Enter a public website domain (for example, example.com)."
    if any(ch.isspace() for ch in value) or "*" in value:
        return "", "Enter a valid single domain without spaces or wildcards."
    candidate = value if "://" in value else f"https://{value}"
    parts = urlsplit(candidate)
    if parts.scheme not in ("https", "http"):
        return "", "Use a standard domain or https:// URL."
    if parts.username or parts.password:
        return "", "Domain must not include credentials."
    if parts.port not in (None, 80, 443):
        return "", "Use a standard public domain without a custom port."
    host = (parts.hostname or "").strip().lower().rstrip(".")
    if not host or "." not in host:
        return "", "Enter a valid public domain name (for example, example.com)."
    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith((".localhost", ".local", ".internal")):
        return "", "Local or internal hostnames cannot be connected."
    try:
        ipaddress.ip_address(host)
        return "", "Use a domain name rather than a raw IP address."
    except ValueError:
        pass
    if len(host) > 253:
        return "", "Domain name is too long."
    labels = host.split(".")
    if not all(_DOMAIN_LABEL_RE.match(label) for label in labels):
        return "", "Domain contains invalid characters or label format."
    if labels[-1].isdigit():
        return "", "Use a valid domain name rather than a numeric host."
    return host, ""


class _VerificationMetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tokens: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta":
            return
        attr_map = {str(k).lower(): str(v or "").strip() for k, v in attrs}
        if attr_map.get("name", "").lower() == VERIFY_META_NAME and attr_map.get("content"):
            self.tokens.append(attr_map["content"])


def _read_bounded(response, max_bytes: int) -> str:
    chunks = []
    total = 0
    for chunk in response.iter_content(chunk_size=2048):
        if not chunk:
            continue
        remaining = max_bytes - total
        if remaining <= 0:
            break
        chunks.append(chunk[:remaining])
        total += min(len(chunk), remaining)
        if total >= max_bytes:
            break
    return b"".join(chunks).decode("utf-8", errors="ignore")


def verify_domain_ownership(domain: str, expected_token: str, method: str = "WELL_KNOWN") -> tuple[bool, str]:
    """Perform an SSRF-safe live verification check against the contractor's domain.

    Returns (verified, detail_message). Redirects are disabled to prevent redirect SSRF.
    """
    host, err = normalize_public_domain(domain)
    if err:
        return False, err
    if not expected_token:
        return False, "Verification token is missing for this workspace."
    method_norm = str(method or "WELL_KNOWN").strip().upper()
    if method_norm not in ("WELL_KNOWN", "META_TAG"):
        return False, "Choose WELL_KNOWN or META_TAG verification."

    url = f"https://{host}{VERIFY_WELL_KNOWN_PATH}" if method_norm == "WELL_KNOWN" else f"https://{host}/"
    if not is_safe_webhook_target(url, allow_http=False):
        return False, "Domain could not be safely resolved to a public IP address."

    max_bytes = MAX_WELL_KNOWN_BYTES if method_norm == "WELL_KNOWN" else MAX_META_HTML_BYTES
    try:
        with requests.get(
            url,
            timeout=REQUEST_TIMEOUT_SECONDS,
            allow_redirects=False,
            stream=True,
            headers={"User-Agent": "BharathApps-DomainVerifier/1.0"},
        ) as resp:
            if resp.status_code != 200:
                return (
                    False,
                    f"Verification URL returned HTTP {resp.status_code}. Expected HTTP 200 without redirects.",
                )
            body = _read_bounded(resp, max_bytes)
    except requests.RequestException:
        return False, "Could not reach the website over HTTPS. Check DNS, SSL, and file path."

    if method_norm == "WELL_KNOWN":
        lines = [line.strip() for line in body.splitlines() if line.strip()]
        if any(secrets.compare_digest(line, expected_token) for line in lines):
            return True, "Domain verified via /.well-known/bharath-verify.txt."
        return False, "Verification file was reached, but it does not contain the exact verification token."

    parser = _VerificationMetaParser()
    parser.feed(body)
    if any(secrets.compare_digest(tok, expected_token) for tok in parser.tokens):
        return True, "Domain verified via homepage meta tag."
    return False, "Homepage was reached, but the bharath-site-verification meta tag did not match."
