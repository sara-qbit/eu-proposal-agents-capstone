"""Accounts (ticket 07): password hashing, session tokens and the registration rules.

Passwords are kept only as Argon2id hashes. Session tokens are random; only their SHA-256
digest is stored, so a database copy cannot be used to sign in.
"""

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta
from typing import Literal

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.errors import OWNER_ONLY, ForbiddenError, UserInputError

Role = Literal["owner", "editor", "viewer"]
# ticket 08: a viewer reads, an editor also writes and runs Actions, an owner also manages members
_RANK: dict[Role, int] = {"viewer": 0, "editor": 1, "owner": 2}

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


def new_secret_token() -> str:
    """A random secret for a session or a share link (only its digest is stored)."""
    return secrets.token_urlsafe(32)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# --- roles (ticket 08) ---------------------------------------------------------------------


def role_allows(role: Role, minimum: Role) -> bool:
    """True when `role` may do what `minimum` may do."""
    return _RANK[role] >= _RANK[minimum]


def check_member_change(
    roles: dict[str, Role], actor_id: str, user_id: str, new_role: Role | None
) -> None:
    """Raise when `actor_id` may not give `user_id` the role `new_role` (None: remove them).

    `roles` holds every member's current role. Owners manage members; anyone may leave (remove
    themselves). A Workspace always keeps at least one owner.
    """
    actor = roles.get(actor_id)
    leaving = new_role is None and actor_id == user_id
    if actor is None or not (leaving or role_allows(actor, "owner")):
        raise ForbiddenError(OWNER_ONLY) if actor else ForbiddenError()
    if user_id not in roles:
        raise UserInputError("This person is not a member of this Workspace.", field="user_id")
    owners = sum(1 for r in roles.values() if r == "owner")
    if roles[user_id] == "owner" and new_role != "owner" and owners == 1:
        raise UserInputError(
            "A Workspace needs at least one owner. Make another member an owner first.",
            field="role",
        )


# --- share tokens (ticket 09) --------------------------------------------------------------

ShareRole = Literal["editor", "viewer"]  # owner is given only from the members list
SHARE_DAYS = (1, 7, 30)
SHARE_DAYS_DEFAULT = 7
SHARE_TOKEN_MAX = 200  # longer input is never a token: refused before hashing
SHARE_INVALID = "This share link is not valid. It may have expired or been revoked."


def share_expiry(days: int, now: datetime) -> datetime:
    """When a link made now for `days` days stops working; only the offered lengths are allowed."""
    if days not in SHARE_DAYS:
        raise UserInputError("A share link lasts 1, 7 or 30 days.", field="days")
    return now + timedelta(days=days)


def share_usable(expires_at: datetime, revoked: bool, now: datetime) -> bool:
    return not revoked and now < expires_at
