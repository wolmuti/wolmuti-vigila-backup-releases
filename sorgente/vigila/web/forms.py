"""Small helpers to read the HTML forms."""
from __future__ import annotations

from fastapi import Request


async def form_data(request: Request):
    return await request.form()


class FormError(ValueError):
    """The text is an i18n key: the page shows it translated."""

    def __init__(self, key: str, **kwargs):
        super().__init__(key)
        self.key, self.kwargs = key, kwargs


def text(form, name: str, required: bool = False) -> str:
    value = str(form.get(name) or "").strip()
    if required and not value:
        raise FormError("form.required")
    return value


def number(form, name: str, low: int, high: int, default: int) -> int:
    value = text(form, name)
    try:
        n = int(value) if value else default
    except ValueError:
        n = low - 1
    if not low <= n <= high:
        raise FormError("form.number", low=low, high=high)
    return n


def lines(form, name: str) -> list[str]:
    return [x.strip() for x in str(form.get(name) or "").splitlines() if x.strip()]


def put(target: dict, name: str, value) -> None:
    """Set the value, or remove the key when it is empty."""
    if value in ("", None, [], {}):
        target.pop(name, None)
    else:
        target[name] = value
