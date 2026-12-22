"""Naming, from a files project, an item of a project whose `work.jira` comes
from a parent that is not on this machine (TCW-131)."""

from __future__ import annotations

import pytest

from tests.objectcli import item, store, tcw  # noqa: F401  (a fixture)
from tests.projectfiles import write_manifest
from tests.statefiles import ITEM_STATE, read_state
from tests.test_inherited_config import jira_mode, made

TICKET = "app.work/APP-1-thing"
FLAGS = [("--blocked-by", "blocked-by", [TICKET]), ("--parent", "parent", TICKET)]


@pytest.fixture
def lib(tmp_path):
    app = made(tmp_path, "app", parents=["gone"], work=jira_mode())
    item(app, "APP-1-thing", ticket="https://acme.atlassian.net/browse/APP-1")
    lib = made(tmp_path, "lib")
    write_manifest(lib, {"app": "../app"})
    return lib


def kept(lib):
    return sorted(p.name for p in store(lib, "work").iterdir() if p.is_dir())


@pytest.mark.parametrize("flag, key, value", FLAGS)
def test_the_reference_is_recorded(tcw, lib, flag, key, value):  # noqa: F811
    assert tcw(["work", "list"], lib.parent / "app").code == 7      # undecided indeed
    ran = tcw(["work", "new", "Wait", flag, TICKET], lib, stdin="x")
    assert ran.code == 0, ran
    [folder] = kept(lib)
    assert read_state(store(lib, "work") / folder / ITEM_STATE)[key] == value
    item(lib, "2026-01-01-y")
    ran = tcw(["work", "edit", "2026-01-01-y", flag, TICKET], lib)
    assert ran.code == 0, ran
    assert read_state(store(lib, "work") / "2026-01-01-y" / ITEM_STATE)[key] == value


@pytest.mark.parametrize("flag", ["--blocked-by", "--parent"])
@pytest.mark.parametrize("wrong", ["app.work/APP-2-none", "app.work/APP-1-Thing"])
def test_an_item_that_is_not_there_is_refused(tcw, lib, flag, wrong):  # noqa: F811
    ran = tcw(["work", "new", "Wait", flag, wrong], lib, stdin="x")
    assert ran.code == 4 and f"no work item {wrong}" in ran.err, ran
    assert kept(lib) == []


def test_list_takes_such_a_parent(tcw, lib):  # noqa: F811
    item(lib, "2026-01-01-y", parent=TICKET)
    ran = tcw(["work", "list", "--parent", TICKET], lib)
    assert (ran.code, ran.out) == (0, "lib.work/2026-01-01-y\n"), ran


def test_such_a_blocker_can_be_removed_again(tcw, lib):  # noqa: F811
    item(lib, "2026-01-01-y", **{"blocked-by": [TICKET, "app.work/APP-9-deleted"]})
    for blocker in (TICKET, "app.work/APP-9-deleted"):
        ran = tcw(["work", "edit", "2026-01-01-y", "--unblocked-by", blocker], lib)
        assert ran.code == 0, ran
    assert "blocked-by" not in read_state(store(lib, "work") / "2026-01-01-y" / ITEM_STATE)
