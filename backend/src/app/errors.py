"""Typed exceptions per layer. Each carries the message shown to the user."""


class AppError(Exception):
    """Base class: `user_message` is safe to show in the UI."""

    status_code = 500
    code = "app_error"

    def __init__(self, user_message: str, *, detail: str = "") -> None:
        super().__init__(detail or user_message)
        self.user_message = user_message
        self.detail = detail


class ExternalAPIError(AppError):
    """An external service (Portal, OpenAlex, arXiv, OpenRouter) failed or timed out."""

    status_code = 502
    code = "external_api_error"

    def __init__(self, source: str, user_message: str, *, detail: str = "") -> None:
        super().__init__(user_message, detail=detail)
        self.source = source


class LLMOutputError(AppError):
    """The model returned output that does not fit the expected Pydantic schema."""

    status_code = 502
    code = "llm_output_error"

    def __init__(
        self,
        user_message: str = "The agent's answer was incomplete, please try again.",
        *,
        detail: str = "",
    ) -> None:
        super().__init__(user_message, detail=detail)


class UserInputError(AppError):
    """The user's input is invalid; `field` points at the form field."""

    status_code = 422
    code = "user_input_error"

    def __init__(self, user_message: str, *, field: str = "", detail: str = "") -> None:
        super().__init__(user_message, detail=detail)
        self.field = field


class CallChangedError(UserInputError):
    """The Workspace's call changed while an agent worked: its result is dropped (C27, C43)."""

    def __init__(self, user_message: str) -> None:
        super().__init__(user_message)


class NotSignedInError(AppError):
    """No valid session (signed out, expired, or wrong email or password)."""

    status_code = 401
    code = "not_signed_in"

    def __init__(self, user_message: str = "Please sign in.", *, detail: str = "") -> None:
        super().__init__(user_message, detail=detail)


class ForbiddenError(AppError):
    """Signed in, but not allowed: not a member of the Workspace, or the role is too low."""

    status_code = 403
    code = "forbidden"

    def __init__(
        self, user_message: str = "You are not a member of this Workspace.", *, detail: str = ""
    ) -> None:
        super().__init__(user_message, detail=detail)


class TooManyRequestsError(AppError):
    """Too many sign-in, register, add-member or share-link attempts (ticket 26)."""

    status_code = 429
    code = "too_many_requests"

    def __init__(self, minutes: int) -> None:
        super().__init__(f"Too many attempts. Please wait {minutes} minutes and try again.")


VIEWER_REFUSED = "Viewers can read this Workspace but cannot change it or run agent Actions."
OWNER_ONLY = "Only an owner can manage the members of this Workspace."
OWNER_ONLY_PRIVACY = "Only an owner can change whether this Workspace shares traces."
OWNER_ONLY_DELETE = "Only an owner can delete this Workspace."


# A validation error whose message is meant for the user: a model raises it as a
# PydanticCustomError of this type, with the field in its context (C52).
USER_MESSAGE_ERROR = "user_message"
INVALID_VALUES = "Some values are not valid."


def from_validation(errors: list[dict]) -> UserInputError:
    """The first of FastAPI's request validation errors as a UserInputError: the model's own
    message when it gives one, else a general message naming the field."""
    first = errors[0] if errors else {}
    if first.get("type") == USER_MESSAGE_ERROR:
        return UserInputError(first["msg"], field=str((first.get("ctx") or {}).get("field", "")))
    loc = [str(x) for x in first.get("loc", ()) if x not in ("body", "query", "path")]
    return UserInputError(INVALID_VALUES, field=loc[0] if loc else "", detail=str(errors)[:500])
