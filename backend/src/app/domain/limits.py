"""Input length caps for every free-text field (safeguard: oversized inputs are refused).

Each cap names the field the way the user sees it, so the refusal says what to shorten.
"""

import json

from pydantic import AfterValidator, BaseModel, TypeAdapter, ValidationError, ValidationInfo
from pydantic_core import PydanticCustomError

from app.errors import UserInputError

MESSAGE_MAX = 2000  # chat messages and the idea to assess
FOCUS_MAX = 500
GUARD_INPUT_MAX = MESSAGE_MAX + FOCUS_MAX + 100  # the message with its focus line

WORKSPACE_NAME_MAX = 100
_CAPS = "check_text_caps"  # validation context key: caps apply to what the user sends


def capped(label: str, limit: int) -> object:
    """A text field's cap, named the way the user sees the field: `Annotated[str, capped(...)]`.

    It applies only when the user's edit is validated (`check_caps`), so older saved text that
    is longer still loads and saves until the user edits that field."""

    def check(value: str, info: ValidationInfo) -> str:
        if info.context and info.context.get(_CAPS) and len(value) > limit:
            raise PydanticCustomError(
                "text_too_long", "{label} is too long: please keep it under {limit} characters.",
                {"label": label, "limit": f"{limit:,}"},
            )  # fmt: skip
        return value

    return AfterValidator(check)


def check_caps(model: type[BaseModel], edit: dict) -> None:
    """Raise UserInputError for the first over-length text in the edited top-level fields."""
    for key, value in edit.items():
        info = model.model_fields.get(key)
        if info is None:
            continue
        try:
            TypeAdapter(info.rebuild_annotation()).validate_python(value, context={_CAPS: True})
        except ValidationError as exc:
            for error in exc.errors():
                if error["type"] == "text_too_long":
                    field = ".".join([key, *(str(part) for part in error["loc"])])
                    raise UserInputError(error["msg"], field=field) from exc


def too_long(label: str, limit: int, field: str) -> UserInputError:
    return UserInputError(
        f"{label} is too long: please keep it under {limit:,} characters.", field=field
    )


def check_text(text: str, label: str, limit: int, field: str) -> None:
    if len(text) > limit:
        raise too_long(label, limit, field)


AGENT_DATA_MAX = 50_000  # one edited agent result (ideas, tables) as JSON
RESUME_MAX = 20_000  # the user's answer to a paused run (consent, draft review)
KEYS_MAX = 500  # the key-question list of an Action


def check_json_size(value: object, label: str, limit: int, field: str) -> None:
    """Cap structured input that carries free text (agent-data edits, resume answers)."""
    check_text(json.dumps(value, ensure_ascii=False, default=str), label, limit, field)
