"""Input length caps for every free-text field (safeguard: oversized inputs are refused).

Each cap names the field the way the user sees it, so the refusal says what to shorten.
"""

import json

from app.domain.workspace import Workspace
from app.errors import UserInputError

MESSAGE_MAX = 2000  # chat messages and the idea to assess
FOCUS_MAX = 500
GUARD_INPUT_MAX = MESSAGE_MAX + FOCUS_MAX + 100  # the message with its focus line

# Workspace text fields: (top-level key, path inside it) -> (label, max characters).
# "*" is every list item or every dict value.
WORKSPACE_NAME_MAX = 100

WORKSPACE_TEXT: dict[tuple[str, ...], tuple[str, int]] = {
    ("name",): ("The Workspace name", WORKSPACE_NAME_MAX),
    ("target",): ("The selected call", 200),
    ("search", "query"): ("Project idea", 2000),
    ("search", "extra"): ("Other key search and expertise", 2000),
    ("search", "cluster"): ("Cluster", 50),
    ("pubs",): ("Publications", 10000),
    ("key_answers", "*"): ("Answer to a key question", 3000),
    ("partners", "*", "name"): ("Partner name", 200),
    ("partners", "*", "country"): ("Partner country", 100),
    ("projects", "*", "name"): ("Funded Project name", 200),
    ("projects", "*", "results"): ("Funded Project results", 2000),
    ("wps", "*", "name"): ("Work package name", 200),
    ("deadline_override", "*"): ("Deadline", 40),
    ("acronym",): ("The acronym", 50),
    ("title",): ("The proposal title", 200),
    ("budget", "*", "pic"): ("PIC", 20),
}


def too_long(label: str, limit: int, field: str) -> UserInputError:
    return UserInputError(
        f"{label} is too long: please keep it under {limit:,} characters.", field=field
    )


def check_text(text: str, label: str, limit: int, field: str) -> None:
    if len(text) > limit:
        raise too_long(label, limit, field)


def _values(node: object, path: tuple[str, ...], at: str):
    """(field path, value) pairs for `path` inside `node`."""
    if not path:
        yield at, node
        return
    head, rest = path[0], path[1:]
    if head == "*":
        items = node.items() if isinstance(node, dict) else enumerate(node or [])
        for key, child in items:
            yield from _values(child, rest, f"{at}.{key}")
    elif isinstance(node, dict) and head in node:
        yield from _values(node[head], rest, f"{at}.{head}" if at else head)


def check_workspace_text(ws: Workspace, keys: set[str]) -> None:
    """Raise UserInputError for the first over-length text in the top-level `keys`."""
    data = ws.model_dump()
    for path, (label, limit) in WORKSPACE_TEXT.items():
        if path[0] not in keys:
            continue
        for field, value in _values(data, path, ""):
            if isinstance(value, str):
                check_text(value, label, limit, field)


AGENT_DATA_MAX = 50_000  # one edited agent result (ideas, tables) as JSON
RESUME_MAX = 20_000  # the user's answer to a paused run (consent, draft review)
KEYS_MAX = 500  # the key-question list of an Action


def check_json_size(value: object, label: str, limit: int, field: str) -> None:
    """Cap structured input that carries free text (agent-data edits, resume answers)."""
    check_text(json.dumps(value, ensure_ascii=False, default=str), label, limit, field)
