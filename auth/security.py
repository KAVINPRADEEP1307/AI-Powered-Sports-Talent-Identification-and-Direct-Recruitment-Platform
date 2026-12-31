"""Password hashing, verification, validation, and security helpers."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from typing import Tuple

_PBKDF2_ITERATIONS = 260_000
_SALT_BYTES = 16
_ALGORITHM = "pbkdf2_sha256"

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.\-]{3,32}$")


def hash_password(plain_text: str) -> str:
    """Hash a password or secret answer using PBKDF2-HMAC-SHA256 with random salt."""
    if not isinstance(plain_text, str) or not plain_text:
        raise ValueError("Password cannot be empty.")
    salt = secrets.token_bytes(_SALT_BYTES)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        plain_text.encode("utf-8"),
        salt,
        _PBKDF2_ITERATIONS,
    )
    return f"{_ALGORITHM}${_PBKDF2_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(plain_text: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash in constant time."""
    if not plain_text or not stored_hash:
        return False
    try:
        parts = stored_hash.split("$")
        if len(parts) != 4 or parts[0] != _ALGORITHM:
            return False
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
    except (ValueError, TypeError):
        return False

    candidate = hashlib.pbkdf2_hmac(
        "sha256",
        plain_text.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(candidate, expected)


def hash_security_answer(answer: str) -> str:
    """Normalize and hash a security question answer."""
    normalized = " ".join(answer.strip().lower().split())
    return hash_password(normalized)


def verify_security_answer(answer: str, stored_hash: str) -> bool:
    """Verify a normalized security question answer."""
    normalized = " ".join((answer or "").strip().lower().split())
    return verify_password(normalized, stored_hash)


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """Validate password complexity rules."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must include at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must include at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must include at least one number."
    if not re.search(r"[^A-Za-z0-9]", password):
        return False, "Password must include at least one special character."
    return True, "Strong password."


def validate_email(email: str) -> bool:
    return bool(EMAIL_PATTERN.match((email or "").strip()))


def validate_username(username: str) -> bool:
    return bool(USERNAME_PATTERN.match((username or "").strip()))


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._\-]", "_", name or "upload")
    return cleaned[:80]
