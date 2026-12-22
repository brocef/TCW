"""`show` of a record that overrides nothing and lacks a part (TCW-133): an
override whose original was moved or removed. The name TCW makes from the
folder is never printed as the record's own."""

from __future__ import annotations

import json
import shutil

import pytest

from tests.objectcli import obj, store, tcw  # noqa: F401  (a fixture)
from tests.projectfiles import write_manifest
from tests.test_inherited_config import made

MADE_UP = "Old Invoice"
ORPHANED = "it overrides nothing, and has no "


@pytest.fixture
def family(tmp_path):
    """`app` builds on `core`; both have `invoice`, and `app` alone has
    `old-invoice`. Only `core`'s records are complete."""
    core = made(tmp_path, "core")
    app = made(tmp_path, "app", parents=["core"])
    write_manifest(app, {"core": "../core"})
    obj(core, "taxonomy", "invoice", name="Invoice")
    obj(core, "capabilities", "invoice", name="Invoice", Status="Supported")
    for axis in ("taxonomy", "capabilities"):
        obj(app, axis, "invoice")
        (obj(app, axis, "old-invoice") / "description.md").write_text("Words.\n")
    return core, app


@pytest.mark.parametrize("axis, named", [("taxonomy", "name; if"),
                                         ("capabilities", "name or Status; if")])
def test_an_orphaned_override_says_it_declares_no_name(tcw, family, axis, named):  # noqa: F811
    _, app = family
    ran = tcw([axis, "show", "old-invoice"], app)
    assert ran.code == 0, ran
    assert "name: (none declared)" in ran.out.splitlines(), ran
    assert MADE_UP not in ran.out + ran.err, ran
    assert f"warning: app.{axis}/old-invoice is incomplete: {ORPHANED}{named}" in ran.err, ran
    # `validate` says it in the same words.
    [said] = [line for line in ran.err.splitlines() if ORPHANED in line]
    assert said.removeprefix("warning: ") in tcw(["validate"], app).out


@pytest.mark.parametrize("axis, key, missing", [
    ("taxonomy", "term", ["name"]), ("capabilities", "capability", ["name", "Status"])])
def test_the_json_names_what_is_missing_and_keeps_name_a_text(tcw, family, axis, key,  # noqa: F811
                                                              missing):
    core, app = family
    record = json.loads(tcw([axis, "show", "old-invoice", "--json"], app).out)[key]
    assert record["missing"] == missing and record["name"] == MADE_UP
    for root in (core, app):                # complete, and an override of it
        assert "missing" not in json.loads(
            tcw([axis, "show", "invoice", "--json"], root).out)[key]


def test_a_missing_description_is_named_as_its_file(tcw, tmp_path):  # noqa: F811
    root = made(tmp_path, "app")
    folder = obj(root, "taxonomy", "till", name="Till")
    (folder / "description.md").unlink()
    ran = tcw(["taxonomy", "show", "till"], root)
    assert "name: Till" in ran.out.splitlines(), ran
    assert f"{ORPHANED}description.md; if" in ran.err, ran


@pytest.mark.parametrize("axis", ["taxonomy", "capabilities"])
def test_an_override_takes_its_name_from_the_original(tcw, family, axis):  # noqa: F811
    _, app = family
    ran = tcw([axis, "show", "invoice"], app)
    assert "name: Invoice" in ran.out.splitlines() and "incomplete" not in ran.err, ran


@pytest.mark.parametrize("axis", ["taxonomy", "capabilities"])
def test_with_the_parent_not_here_the_name_is_not_known(tcw, family, axis):  # noqa: F811
    core, app = family
    shutil.rmtree(core)
    ran = tcw([axis, "show", "invoice"], app)
    assert ran.code == 0, ran
    assert "name: (not known: inherited content could not be read)" in ran.out, ran
    assert "name: Invoice" not in ran.out and "is incomplete" not in ran.err, ran
    raw = tcw([axis, "show", "invoice", "--json"], app).out
    assert '"partial": true' in raw and '"missing"' not in raw
    obj(app, axis, "own", name="Own")
    assert "name: Own" in tcw([axis, "show", "own"], app).out.splitlines()


def test_the_web_app_is_not_sent_the_new_facts(family, monkeypatch):
    from tcw.serve.records import jsonable
    from tcw.store.fs import FsTaxonomyStore
    _, app = family
    monkeypatch.chdir(app)
    sent = jsonable(FsTaxonomyStore.open(app).get_term_detail("old-invoice").term)
    assert not {"missing", "unnamed"} & set(sent), sent
    assert store(app, "taxonomy").is_dir()
