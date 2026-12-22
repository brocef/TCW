"""The order `tcw work list --sort` gives (TCW-50 D1, D2), on items alone."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from tcw.work.model import Item, Slug
from tcw.work.order import DEFAULT_ORDER, ordered


def item(name: str, **given) -> Item:
    kept = {"title": name, "stage": "request", "created": date(2026, 1, 1), "priority": "medium",
            "effort": None, "complexity": None, "tags": (), "assignee": None, "parent": None,
            "blocked_by": ()}
    if "parent" in given:
        given["parent"] = Slug("p", given["parent"])
    return Item(slug=Slug("p", name), **{**kept, **given})


def names(items, *how) -> str:
    return " ".join(i.slug.folder for i in ordered(items, *how))


SETS = {
    "priority": [item("a", priority="lowest"), item("b", priority="highest"),
                 item("c", priority=None), item("d", priority="high"),
                 item("e", priority="highest"), item("f", priority="Urgent")],
    "effort": [item("a", effort="very-high"), item("b", effort="low"), item("c"),
               item("d", effort="medium"), item("e", effort="low")],
    "title": [item("a", title="beta"), item("b", title="Alpha"), item("c", title="alpha")],
    "created": [item("a", created=date(2026, 1, 2)),
                # The same moment as `a`, written in another time zone; then a later one.
                item("b", created=datetime(2026, 1, 2, 5, tzinfo=timezone(timedelta(hours=5)))),
                item("c", created=datetime(2026, 1, 2, 0, 1, tzinfo=timezone.utc)),
                item("d", created=date(2025, 12, 31)), item("e", created=None)],
}


@pytest.mark.parametrize("key, up, down", [
    ("priority", "a d b e c f", "b e d a c f"),
    ("effort", "b e d a c", "a d b e c"),
    ("title", "b c a", "a b c"),
    ("created", "d a b c e", "c a b d e")])
def test_each_key_in_both_directions(key, up, down):
    items = SETS[key]
    assert names(items, key, "asc") == names(items[::-1], key, "asc") == up
    assert names(items, key, "desc") == names(items[::-1], key, "desc") == down
    assert names(items, key) == {"asc": up, "desc": down}[DEFAULT_ORDER[key]]


def test_children_follow_their_parent_and_are_sorted_among_themselves():
    items = [item("a", priority="low"), item("b", priority="high"),
             item("a1", priority="low", parent="a"), item("a2", priority="highest", parent="a"),
             item("a2x", priority="lowest", parent="a2"), item("z", parent="gone",
                                                               priority="highest")]
    assert names(items, "priority") == "z b a a2 a2x a1"


def test_a_circle_of_parents_loses_no_item():
    items = [item("a", parent="b"), item("b", parent="a"), item("c", parent="a"),
             item("s", parent="s")]
    assert names(items, "title") == "a c b s"
