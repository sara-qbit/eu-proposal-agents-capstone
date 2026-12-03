"""Accounts (ticket 07): password hashing, session tokens and the registration rules.

Passwords are kept only as Argon2id hashes. Session tokens are random; only their SHA-256
digest is stored, so a database copy cannot be used to sign in.
"""

import hashlib
import hmac
import re
import secrets
from typing import Literal

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.errors import UserInputError

Role = Literal["owner", "editor", "viewer"]

PASSWORD_MIN = 12
PASSWORD_MAX = 128
EMAIL_MAX = 254
SESSION_DAYS = 14
SESSION_COOKIE = "eu_session"

_hasher = PasswordHasher()  # argon2id with the library's current recommended parameters
# verified when the email is unknown, so a wrong email takes as long as a wrong password
_DUMMY_HASH = _hasher.hash("not a password of anyone")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalise_email(email: str) -> str:
    return email.strip().lower()


def check_registration(email: str, password: str, invite_code: str, expected_code: str) -> str:
    """Return the normalised email, or raise the first rule the input breaks."""
    if expected_code and not hmac.compare_digest(invite_code.encode(), expected_code.encode()):
        raise UserInputError("This invite code is not valid.", field="invite_code")
    email = normalise_email(email)
    if len(email) > EMAIL_MAX or not _EMAIL.match(email):
        raise UserInputError("Enter a valid email address.", field="email")
    if not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        raise UserInputError(
            f"The password needs {PASSWORD_MIN} to {PASSWORD_MAX} characters.", field="password"
        )
    return email


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(stored_hash: str | None, password: str) -> bool:
    """True when the password matches; always does the same work, also for unknown emails."""
    try:
        return _hasher.verify(stored_hash or _DUMMY_HASH, password) and stored_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(stored_hash: str) -> bool:
    return _hasher.check_needs_rehash(stored_hash)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
