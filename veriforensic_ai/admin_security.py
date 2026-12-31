"""Enterprise Security Headers, PBKDF2 Credential Hashing & Brute-Force Shield."""

import hashlib
import hmac
import os
import re
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Tuple

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

DEFAULT_ADMIN_USERNAME = (os.getenv("ADMIN_USERNAME") or "admin").strip()
DEFAULT_ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD") or os.urandom(24).hex()

_FAILED_LOGINS: Dict[str, Deque[float]] = defaultdict(deque)
_LOCKOUT_WINDOW = 900.0  # 15 minutes
_MAX_ATTEMPTS = 5
_ALL_FAILS: Deque[float] = deque()

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach hardened institutional security headers to every HTTP response."""

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response

def hash_password(plain_password: str, salt_hex: str | None = None) -> Tuple[str, str]:
    """Generate a cryptographic PBKDF2-SHA256 password hash and salt."""
    salt = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, 200_000)
    return salt.hex(), digest.hex()

def check_bruteforce_lockout(client_key: str) -> Tuple[bool, str]:
    """Check whether client session is temporarily locked out due to failed logins."""
    now = time.monotonic()
    while _ALL_FAILS and (now - _ALL_FAILS[0]) > _LOCKOUT_WINDOW:
        _ALL_FAILS.popleft()
    if len(_ALL_FAILS) >= 30:
        return False, "Security Lockout: Too many failed attempts. Locked for 15 minutes."
    attempts = _FAILED_LOGINS[client_key]
    while attempts and (now - attempts[0]) > _LOCKOUT_WINDOW:
        attempts.popleft()
    if len(attempts) >= _MAX_ATTEMPTS:
        return False, "Security Lockout: Too many failed attempts. Locked for 15 minutes."
    return True, "OK"

def verify_credentials_constant_time(
    client_key: str,
    input_user: str,
    input_pass: str,
    stored_user: str,
    stored_salt: str,
    stored_hash: str,
) -> Tuple[bool, str]:
    """Verify username and PBKDF2 password hash using constant-time comparison."""
    allowed, lock_msg = check_bruteforce_lockout(client_key)
    if not allowed:
        return False, lock_msg

    _, candidate_hash = hash_password(input_pass, stored_salt)
    user_ok = hmac.compare_digest(input_user.strip().encode("utf-8"), stored_user.encode("utf-8"))
    pass_ok = hmac.compare_digest(candidate_hash, stored_hash)

    if user_ok and pass_ok:
        _FAILED_LOGINS[client_key].clear()
        return True, "Authenticated"

    _FAILED_LOGINS[client_key].append(time.monotonic())
    _ALL_FAILS.append(time.monotonic())
    rem = _MAX_ATTEMPTS - len(_FAILED_LOGINS[client_key])
    return False, f"Invalid admin username or password. {rem} attempt(s) left before lockout."

def sanitize_user_text(raw_text: str, max_len: int = 400) -> str:
    """Strip HTML/script tags to prevent Stored XSS attacks in customer reviews."""
    no_tags = re.sub(r"<[^>]*>", "", raw_text or "")
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", no_tags).strip()
    return cleaned[:max_len]
