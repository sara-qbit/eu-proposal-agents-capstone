"""Rate limits on the public demo (ticket 26): sign-in, register, adding a member by email
(C30: it tells whether an account exists) and joining by share link (C32) are limited per client
address, and wrong passwords per email (C25: password guessing, ~50 ms of Argon2 per attempt)."""

from fastapi import Depends, Request

from app.config import get_settings
from app.domain.rate_limit import SlidingWindow
from app.errors import TooManyRequestsError

_windows: dict[str, SlidingWindow] = {}


def _window(name: str, limit: int) -> SlidingWindow:
    """One counter per name; a changed setting starts a fresh one."""
    seconds = get_settings().rate_limit_minutes * 60
    window = _windows.get(name)
    if window is None or (window.limit, window.seconds) != (limit, seconds):
        window = _windows[name] = SlidingWindow(limit, seconds)
    return window


def _refuse() -> TooManyRequestsError:
    return TooManyRequestsError(get_settings().rate_limit_minutes)


def client_address(request: Request) -> str:
    """The browser's address: the first X-Forwarded-For entry, which the frontend's host
    (Vercel) sets, else the connecting address (local use without a proxy)."""
    first = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return first or (request.client.host if request.client else "unknown")


def per_address(route: str):
    """A route dependency: at most `requests_per_address` calls per address and window."""

    async def check(request: Request) -> None:
        limit = get_settings().requests_per_address
        if not _window(route, limit).hit(client_address(request)):
            raise _refuse()

    return Depends(check)


def check_failed_sign_ins(email: str) -> None:
    """Refuse every sign-in to an email that had too many wrong passwords in the window."""
    if _window("failed-sign-in", get_settings().failed_sign_ins_per_email).full(email):
        raise _refuse()


def record_failed_sign_in(email: str) -> None:
    _window("failed-sign-in", get_settings().failed_sign_ins_per_email).record(email)


def reset() -> None:
    """Forget every count (tests)."""
    _windows.clear()
