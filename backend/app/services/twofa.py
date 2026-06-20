"""TOTP-based two-factor authentication helpers.

Implements RFC 6238 TOTP without extra dependencies so 2FA works out of the box.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time


def generate_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("utf-8").rstrip("=")


def _hotp(secret: str, counter: int, digits: int = 6) -> str:
    padding = "=" * ((8 - len(secret) % 8) % 8)
    key = base64.b32decode(secret.upper() + padding)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % (
        10**digits
    )
    return str(code).zfill(digits)


def verify_totp(secret: str | None, code: str, window: int = 1, period: int = 30) -> bool:
    if not secret or not code:
        return False
    counter = int(time.time() // period)
    for drift in range(-window, window + 1):
        if hmac.compare_digest(_hotp(secret, counter + drift), code.strip()):
            return True
    return False


def provisioning_uri(secret: str, email: str, issuer: str = "DerivAITrader") -> str:
    return (
        f"otpauth://totp/{issuer}:{email}?secret={secret}"
        f"&issuer={issuer}&algorithm=SHA1&digits=6&period=30"
    )
