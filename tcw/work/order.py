"""The order `tcw work list --sort` prints items in (TCW-50). It works on the
items a backend returned, so it is the same whatever keeps them."""

from __future__ import annotations

from datetime import datetime, time, timezone
from typing import Any, Iterable

from tcw.work.model import PRIORITIES, SIZES, Item, Slug


def _moment(item: Item) -> datetime | None:
    """When the item was made. One recorded with a date alone counts as made
    when that day began."""
    at = item.created
    if at is None:
        return None
    if not isinstance(at, datetime):
        at = datetime.combine(at, time())
    return at if at.tzinfo is not None else at.replace(tzinfo=timezone.utc)


def _step(scale: tuple[str, ...], value: str | None) -> int | None:
    return scale.index(value) if value in scale else None


#: Each key's value, None when the item has none, lowest first when ascending.
VALUES = {
    "created": _moment,
    "priority": lambda item: _step(PRIORITIES[::-1], item.priority),
    "effort": lambda item: _step(SIZES, item.effort),
    "title": lambda item: item.title.casefold(),
}
#: The direction of a key when none is asked for: the row a person most likely
#: wants first.
DEFAULT_ORDER = {"created": "desc", "priority": "desc", "effort": "asc", "title": "asc"}


def _flat(items: Iterable[Item], key: str, descending: bool) -> list[Item]:
    value = VALUES[key]
    named = sorted(items, key=lambda item: str(item.slug))
    known = [item for item in named if value(item) is not None]

    def of(item: Item) -> Any:
        return value(item)
    # `reverse` keeps equal items in the order they had, which is by name.
    known.sort(key=of, reverse=descending)
    return known + [item for item in named if value(item) is None]


def ordered(items: Iterable[Item], key: str, order: str | None = None) -> list[Item]:
    """`items`, one project's, by `key`: an item with no value for it last,
    equal ones by identifier, and each one whose parent is among them right
    after that parent and its earlier children (Design D1, D2)."""
    items = _flat(items, key, (order or DEFAULT_ORDER[key]) == "desc")
    parents = {item.slug: item.parent for item in items}

    def circular(slug: Slug) -> bool:
        seen, at = {slug}, parents.get(slug)
        while at in parents:
            if at in seen:
                return at == slug
            seen |= {at}
            at = parents[at]
        return False
    children: dict[Slug | None, list[Item]] = {}
    for item in items:
        nested = item.parent in parents and not circular(item.slug)
        children.setdefault(item.parent if nested else None, []).append(item)
    out: list[Item] = []
    waiting = children.get(None, [])[::-1]
    while waiting:
        item = waiting.pop()
        out.append(item)
        waiting += children.get(item.slug, [])[::-1]
    return out
