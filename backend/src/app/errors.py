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
