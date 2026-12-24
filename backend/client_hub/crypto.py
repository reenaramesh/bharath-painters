"""Cryptographic helpers for client_hub API keys, HMAC signatures, and secrets."""

import base64
import hashlib
import hmac
import secrets
import time
from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings

FORBIDDEN_SECRET_KEYS = frozenset({
    "password",
    "passwordhash",
    "password_hash",
    "salt",
    "session",
    "sessiontoken",
    "session_token",
    "token",
    "tokenhash",
    "token_hash",
    "resettoken",
    "reset_token",
    "cookie",
    "secret",
    "apikey",
    "api_key",
    "hmacsecret",
    "hmac_secret",
    "privatekey",
    "private_key",
})

DEFAULT_MAX_SKEW_SECONDS = 300


def _fernet_from_secret(raw_secret: str, salt: str) -> Fernet:
    digest = hashlib.sha256((raw_secret + salt).encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def _cipher() -> MultiFernet:
    ciphers = []
    dedicated_key = str(getattr(settings, "CLIENT_HUB_ENCRYPTION_KEY", "") or "").strip()
    if dedicated_key:
        try:
            ciphers.append(Fernet(dedicated_key.encode("utf-8")))
        except (ValueError, TypeError):
            ciphers.append(_fernet_from_secret(dedicated_key, ":client-hub-dedicated:v1"))
    ciphers.append(_fernet_from_secret(settings.SECRET_KEY, ":client-hub-secrets:v1"))
    return MultiFernet(ciphers)


def encrypt_secret(value: str) -> str:
    return _cipher().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    try:
        return _cipher().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError):
        return ""


def generate_api_key() -> tuple[str, str, str]:
    """Return (raw_key, key_prefix, sha256_hex_hash). Raw key is shown once only."""
    raw = "bhc_" + secrets.token_urlsafe(32)
    return raw, raw[:12], hash_api_key(raw)


def generate_hmac_secret() -> str:
    return secrets.token_urlsafe(32)


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(str(raw_key or "").encode("utf-8")).hexdigest()


def sign_payload(secret: str, timestamp: str, raw_body: bytes) -> str:
    message = f"{timestamp}.".encode("utf-8") + raw_body
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_hmac_signature(
    secret: str,
    timestamp_header: str,
    signature_header: str,
    raw_body: bytes,
    *,
    max_skew_seconds: int = DEFAULT_MAX_SKEW_SECONDS,
    now_ts: float | None = None,
) -> tuple[bool, str]:
    if not secret or not timestamp_header or not signature_header:
        return False, "missing_signature_headers"
    try:
        ts = int(str(timestamp_header).strip())
    except (TypeError, ValueError):
        return False, "invalid_timestamp"
    current = int(time.time() if now_ts is None else now_ts)
    if abs(current - ts) > max_skew_seconds:
        return False, "timestamp_expired"
    provided = str(signature_header).strip()
    if provided.lower().startswith("sha256="):
        provided = provided[7:].strip()
    if not provided:
        return False, "empty_signature"
    expected = sign_payload(secret, str(ts), raw_body)
    if not hmac.compare_digest(expected, provided.lower()):
        return False, "signature_mismatch"
    return True, "ok"


def find_forbidden_secret_keys(payload, prefix="") -> list[str]:
    """Recursively detect credential/password/session keys rejected on user sync."""
    hits = []
    if isinstance(payload, dict):
        for key, value in payload.items():
            normalized = str(key or "").strip().lower().replace("-", "_")
            path = f"{prefix}.{key}" if prefix else str(key)
            if normalized in FORBIDDEN_SECRET_KEYS or normalized.endswith("_password") or normalized.endswith("_token"):
                hits.append(path)
            else:
                hits.extend(find_forbidden_secret_keys(value, path))
    elif isinstance(payload, list):
        for idx, item in enumerate(payload):
            hits.extend(find_forbidden_secret_keys(item, f"{prefix}[{idx}]"))
    return hits
