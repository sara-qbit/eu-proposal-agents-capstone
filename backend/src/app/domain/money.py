"""Money as people read it."""


def euro(n: float) -> str:
    return "€" + f"{round(n):,}"
