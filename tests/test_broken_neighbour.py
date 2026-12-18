"""One object is read, and set, while another object's state file is malformed
(TCW-252). The helpers, and the `tcw` and `home` fixtures, are
`tests/test_tree_inheritance.py`'s."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.statefiles import CAPABILITY_STATE, STATE_OF, read_state
from tests.test_tree_inheritance import (capability, home, inherits, listed,  # noqa: F401
                                         project, record, tcw, term)


def break_state(root: Path, axis: str, path: str) -> Path:
    """Make the state file at `path` something YAML cannot parse."""
    file = root / "docs" / axis / path / STATE_OF[axis]
    assert file.is_file()
    file.write_text("a: [\n", encoding="utf-8")
    return file


@pytest.fixture
def shop(tmp_path) -> Path:
    root = project(tmp_path, "shop")
    for name in ("one", "two"):
        capability(root, name, name=name.title(), Status="Supported", description="Text.")
        term(root, f"t-{name}", name=name.title(), kind="Vocabulary", description="Text.")
    return root


@pytest.mark.parametrize("argv", [("one",), ("one", "--scope", "own"),
                                  ("shop.capabilities/one",)])
def test_show_of_a_capability_beside_a_broken_one(shop, tcw, argv):
    before = record(tcw(shop, "capabilities", "show", *argv, "--json"), "capability")
    break_state(shop, "capabilities", "two")
    after = tcw(shop, "capabilities", "show", *argv, "--json")
    assert record(after, "capability") == before and after.err == "", after


def test_the_date_beside_a_broken_capability_is_the_same(shop):
    from tcw.store.fs import FsCapabilitiesStore
    before = FsCapabilitiesStore.open(shop).get_local("one").modified
    break_state(shop, "capabilities", "two")
    assert before and FsCapabilitiesStore.open(shop).get_local("one").modified == before


def test_show_of_an_inherited_capability_whose_project_has_a_broken_one(
        shop, tmp_path, tcw):
    app = project(tmp_path, "app")
    inherits(app, shop)
    argv = ("capabilities", "show", "one", "--json")
    before = record(tcw(app, *argv, "--scope", "up"), "capability")
    break_state(shop, "capabilities", "two")
    assert before["owner"] == "shop"
    assert record(tcw(app, *argv, "--scope", "up"), "capability") == before


def test_set_of_a_capability_beside_a_broken_one_says_it_worked(shop, tcw):
    break_state(shop, "capabilities", "two")
    ran = tcw(shop, "capabilities", "set", "one", "--status", "Partial")
    assert ran.code == 0, ran
    assert read_state(shop / "docs/capabilities/one" / CAPABILITY_STATE)["Status"] == "Partial"


def test_show_of_a_term_beside_a_broken_one(shop, tcw):
    break_state(shop, "taxonomy", "t-two")
    assert record(tcw(shop, "taxonomy", "show", "t-one", "--json"), "term")["name"] == "One"


def test_a_list_still_stops_and_names_the_broken_file(shop, tcw):
    """An answer without the broken record would look complete and not be."""
    assert listed(tcw(shop, "capabilities", "list"))
    file = break_state(shop, "capabilities", "two")
    ran = tcw(shop, "capabilities", "list")
    assert ran.code == 1 and str(file.relative_to(shop)) in ran.err, ran
