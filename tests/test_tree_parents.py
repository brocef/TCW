"""`parent:` for terms and capabilities (TCW-111 Design 3.1, 3.3, 3.4; AC 11,
13, 15, and choices 3 and 9 of the plan), and the warning where an object's
folder and its `parent` disagree (Design 3.2, row m; AC 12)."""

from __future__ import annotations

import json
import shutil

import pytest

from tests.objectcli import findings, obj, project, store, tcw  # noqa: F401
from tests.projectfiles import connect_projects, write_manifest
from tests.statefiles import CAPABILITY_STATE, TAXONOMY_STATE, read_state


@pytest.fixture
def demo(tmp_path):
    root = project(tmp_path, work={})
    obj(root, "capabilities", "cli/x", name="X", Status="Missing")
    obj(root, "capabilities", "cli/y", name="Y", Status="Missing")
    return root


def state(root, namespace, id_path):
    name = {"taxonomy": TAXONOMY_STATE, "capabilities": CAPABILITY_STATE}[namespace]
    return read_state(store(root, namespace) / id_path / name)


def snapshot(*roots):
    return [sorted((str(p.relative_to(r)), p.read_bytes() if p.is_file() else None)
                   for p in r.rglob("*") if ".git" not in p.parts) for r in roots]


# -- AC 11 ------------------------------------------------------------------------

def test_a_term_added_under_a_parent_records_it(tcw, demo):
    assert tcw(["taxonomy", "add", "Invoice"], demo).code == 0
    added = tcw(["taxonomy", "add", "Refund", "--parent", "invoice"], demo)
    assert (added.code, added.out) == (0, "demo.taxonomy/invoice/refund\n"), added
    assert state(demo, "taxonomy", "invoice/refund")["parent"] == "demo.taxonomy/invoice"
    shown = json.loads(tcw(["taxonomy", "show", "invoice/refund", "--json"], demo).out)
    assert shown["term"]["parent"] == "demo.taxonomy/invoice"
    assert list(shown["term"])[:3] == ["full-id", "owner", "parent"]
    root = json.loads(tcw(["taxonomy", "show", "invoice", "--json"], demo).out)
    assert root["term"]["parent"] is None
    text = tcw(["taxonomy", "show", "invoice/refund"], demo).out.splitlines()
    assert text[2] == "parent: demo.taxonomy/invoice"


def test_a_term_added_flat_under_a_parent_is_made_at_the_root(tcw, demo):
    assert tcw(["taxonomy", "add", "Invoice"], demo).code == 0
    added = tcw(["taxonomy", "add", "Refund", "--parent", "invoice", "--flat"], demo)
    assert (added.code, added.out) == (0, "demo.taxonomy/refund\n"), added
    assert "not nested" not in added.err
    assert state(demo, "taxonomy", "refund")["parent"] == "demo.taxonomy/invoice"
    assert not (store(demo, "taxonomy") / "invoice" / "refund").exists()


@pytest.mark.parametrize("command", [["taxonomy", "add", "Refund"],
                                     ["capabilities", "add", "cli/w"]])
def test_flat_without_a_parent_is_refused_making_nothing(tcw, demo, command):
    before = snapshot(demo)
    refused = tcw([*command, "--flat"], demo)
    assert refused.code == 2 and "--parent" in refused.err, refused
    empty = tcw([*command, "--parent", "", "--flat"], demo)
    assert empty.code == 2 and "--parent" in empty.err, empty
    assert snapshot(demo) == before


# TCW-118: the path is read inside the parent's folder, unless it already
# starts there (the 4.0 form, which keeps working).
@pytest.mark.parametrize("given, made", [
    ("w", "cli/x/w"),
    ("cli/x/w", "cli/x/w"),
])
def test_a_capability_added_with_a_parent_is_made_inside_it(tcw, demo, given, made):
    added = tcw(["capabilities", "add", given, "--parent", "cli/x"], demo)
    assert (added.code, added.out) == (0, f"demo.capabilities/{made}\n"), added
    assert added.err.count("warning") == 0, added.err
    assert state(demo, "capabilities", made)["parent"] == "demo.capabilities/cli/x"
    shown = json.loads(tcw(["capabilities", "show", made, "--json"], demo).out)
    assert shown["capability"]["parent"] == "demo.capabilities/cli/x"
    assert "parent" not in shown["capability"]["fields"]


def test_a_folder_between_is_refused(tcw, demo):
    """TCW-118 decision 4, as revised at implement: `extra/` inside the
    parent's folder would be a folder with no state file inside a
    capability's folder, which `tcw validate` rejects."""
    before = snapshot(demo)
    refused = tcw(["capabilities", "add", "extra/w", "--parent", "cli/x"], demo)
    assert refused.code == 2, refused
    assert "extra/w is read inside cli/x's folder" in refused.err
    assert "only capabilities and resources/" in refused.err
    assert "such as w" in refused.err and "--flat" in refused.err
    long = tcw(["capabilities", "add", "cli/x/extra/w", "--parent", "cli/x"], demo)
    assert long.code == 2, long
    assert "such as w" in long.err and "--flat" not in long.err
    # No capability is at cli/x/extra, so none is suggested as the parent.
    assert "--parent" not in long.err
    assert snapshot(demo) == before


@pytest.mark.parametrize("given", ["sub/w", "cli/x/sub/w"])
def test_a_path_deeper_than_one_part_inside_the_parent_is_refused(tcw, demo, given):
    """TCW-118 decision 4, as revised in review round 2: a capability between
    would hold the folder, and its parent would disagree with it, so the
    deeper capability is to be given as the parent instead."""
    obj(demo, "capabilities", "cli/x/sub", name="Sub", Status="Missing",
        parent="demo.capabilities/cli/x")
    before = snapshot(demo)
    refused = tcw(["capabilities", "add", given, "--parent", "cli/x"], demo)
    assert refused.code == 2, refused
    assert "--parent cli/x/sub" in refused.err
    assert ("--flat" in refused.err) == (given == "sub/w")
    assert snapshot(demo) == before


def test_a_path_equal_to_the_parents_is_refused_without_a_wrong_suggestion(tcw, demo):
    before = snapshot(demo)
    refused = tcw(["capabilities", "add", "cli/x", "--parent", "cli/x"], demo)
    assert refused.code == 2, refused
    assert "cli/x is the parent's own path" in refused.err
    assert "such as x" not in refused.err and "cli/x/<name>" in refused.err
    assert snapshot(demo) == before


def test_a_capability_added_flat_with_a_parent_is_made_at_its_path(tcw, demo):
    added = tcw(["capabilities", "add", "cli/w", "--parent", "cli/x", "--flat"], demo)
    assert (added.code, added.out) == (0, "demo.capabilities/cli/w\n"), added
    assert added.err.count("warning") == 0 and "not nested" not in added.err, added.err
    assert state(demo, "capabilities", "cli/w")["parent"] == "demo.capabilities/cli/x"


def test_a_capability_whose_folder_and_parent_disagree_is_made_with_a_warning(tcw, demo):
    added = tcw(["capabilities", "add", "cli/x/z", "--parent", "cli/y", "--flat"], demo)
    assert added.code == 0, added.err
    assert state(demo, "capabilities", "cli/x/z")["parent"] == "demo.capabilities/cli/y"
    assert "sits in the folder of demo.capabilities/cli/x" in added.err
    assert "parent: decides" in added.err


def test_set_parent_and_clear_it(tcw, demo):
    assert tcw(["capabilities", "add", "cli/w"], demo).code == 0
    assert tcw(["capabilities", "set", "cli/w", "--parent", "cli/x"], demo).code == 0
    assert state(demo, "capabilities", "cli/w")["parent"] == "demo.capabilities/cli/x"
    assert tcw(["capabilities", "set", "cli/w", "--parent", ""], demo).code == 0
    # TCW-112 Design 4.2: a cleared field is written as an explicit null on
    # every object of the project's own, which for one that overrides
    # nothing means the same as no key.
    assert state(demo, "capabilities", "cli/w")["parent"] is None
    shown = tcw(["capabilities", "show", "cli/w", "--json"], demo)
    assert json.loads(shown.out)["capability"].get("parent") is None


# -- TCW-121: the parent of a term that exists --------------------------------------

@pytest.fixture
def terms(tcw, demo):
    for name in ("Invoice", "Refund"):
        assert tcw(["taxonomy", "add", name], demo, "Text.\n").code == 0
    return demo


def test_set_a_terms_parent_and_clear_it(tcw, terms):
    done = tcw(["taxonomy", "set", "refund", "--parent", "invoice"], terms)
    assert (done.code, done.out, done.err) == (
        0, "", "wrote docs/taxonomy/refund/tcw-taxonomy.yaml\n"), done
    assert state(terms, "taxonomy", "refund")["parent"] == "demo.taxonomy/invoice"
    again = tcw(["taxonomy", "set", "refund", "--parent", "demo.taxonomy/invoice"], terms)
    assert (again.code, again.err) == (0, "demo.taxonomy/refund: nothing changed\n"), again
    assert tcw(["taxonomy", "set", "refund", "--parent", ""], terms).code == 0
    assert state(terms, "taxonomy", "refund")["parent"] is None
    assert findings(tcw(["validate"], terms)) == []


def test_a_parent_and_labels_are_set_together(tcw, terms):
    done = tcw(["taxonomy", "set", "refund", "--label", "tier=core", "--parent", "invoice"],
               terms)
    assert done.code == 0 and done.err.count("wrote ") == 1, done
    written = state(terms, "taxonomy", "refund")
    assert (written["parent"], written["labels"]) == ("demo.taxonomy/invoice", {"tier": "core"})
    neither = tcw(["taxonomy", "set", "refund"], terms)
    assert neither.code == 2 and "give --parent, or at least one --label" in neither.err


@pytest.mark.parametrize("term, parent, words", [
    ("invoice", "invoice", "parent names the term itself"),
    ("invoice", "refund", "parent would form a loop: demo.taxonomy/invoice -> "
                          "demo.taxonomy/refund -> demo.taxonomy/invoice"),
    ("invoice", "nothing", "nothing"),
])
def test_a_parent_that_cannot_be_is_refused(tcw, terms, term, parent, words):
    assert tcw(["taxonomy", "set", "refund", "--parent", "invoice"], terms).code == 0
    before = snapshot(terms)
    done = tcw(["taxonomy", "set", term, "--parent", parent], terms)
    assert done.code == (4 if parent == "nothing" else 2) and words in done.err, done
    assert snapshot(terms) == before


def test_the_warning_after_a_move_names_a_command_that_ends_it(tcw, terms):
    import shlex
    moved = tcw(["taxonomy", "move", "refund", "--into", "invoice"], terms)
    assert moved.code == 0, moved
    named = moved.err.split("set it with `tcw ")[1].split("`")[0]
    assert named == "taxonomy set invoice/refund --parent invoice"
    done = tcw(shlex.split(named), terms)
    assert done.code == 0 and "warning" not in done.err, done
    assert findings(tcw(["validate"], terms)) == []


def test_setting_another_parent_than_the_folders_warns(tcw, terms):
    assert tcw(["taxonomy", "add", "Other"], terms, "Text.\n").code == 0
    assert tcw(["taxonomy", "move", "refund", "--into", "invoice"], terms).code == 0
    done = tcw(["taxonomy", "set", "invoice/refund", "--parent", "other"], terms)
    assert done.code == 0 and "warning: demo.taxonomy/invoice/refund sits in" in done.err, done


def test_a_terms_parent_in_another_project_and_in_an_override(tcw, tmp_path):
    base = project(tmp_path, "base", work={})
    obj(base, "taxonomy", "money", name="Money")
    obj(base, "taxonomy", "money/fee", name="Fee", parent="base.taxonomy/money")
    child = project(tmp_path, "child", work={})
    obj(child, "taxonomy", "refund", name="Refund")
    connect_projects(child, "parent", "base")
    write_manifest(child, {"base": "../base"})
    before = snapshot(base)
    assert tcw(["taxonomy", "set", "refund", "--parent", "base.taxonomy/money"], child).code == 0
    assert state(child, "taxonomy", "refund")["parent"] == "base.taxonomy/money"
    assert (store(child, "taxonomy") / "refund").is_dir()
    cleared = tcw(["taxonomy", "set", "money/fee", "--parent", ""], child)
    assert cleared.code == 0, cleared
    assert state(child, "taxonomy", "money/fee") == {"parent": None}
    shown = json.loads(tcw(["taxonomy", "show", "money/fee", "--json"], child).out)
    assert shown["term"]["parent"] is None
    itself = tcw(["taxonomy", "set", "money", "--parent", "base.taxonomy/money"], child)
    assert itself.code == 2 and "parent names the term itself" in itself.err, itself
    assert snapshot(base) == before


def test_the_folder_is_warned_about_though_a_parent_project_is_missing(tcw, terms):
    assert tcw(["taxonomy", "move", "refund", "--into", "invoice"], terms).code == 0
    connect_projects(terms, "parent", "gone")
    done = tcw(["taxonomy", "set", "invoice/refund", "--parent", ""], terms)
    assert done.code == 0 and "wrote " in done.err and "warning: demo.taxonomy/invoice/refund " \
        "sits in" in done.err, done


def test_a_terms_parent_as_front_matter(tcw, terms):
    assert tcw(["project", "convert-records", "--to", "front-matter"], terms).code == 0
    done = tcw(["taxonomy", "set", "refund", "--parent", "invoice"], terms)
    assert done.code == 0, done
    text = (store(terms, "taxonomy") / "refund" / "description.md").read_text()
    assert "parent: demo.taxonomy/invoice\n" in text and text.endswith("Text.\n"), text
    assert findings(tcw(["validate"], terms)) == []


# -- AC 13 ------------------------------------------------------------------------

@pytest.mark.parametrize("parent, words", [
    ("demo.taxonomy/x", "names a term"),
    ("demo.capabilities/cli/x/bad", "dangling parent ref"),
    ("demo.capabilities/cli/v", "parent names the object itself"),
])
def test_a_bad_capability_parent_is_an_error(tcw, demo, parent, words):
    obj(demo, "capabilities", "cli/v", name="V", Status="Missing",
        parent=parent)
    checked = tcw(["validate"], demo)
    assert checked.code == 1
    assert any(f.startswith("error: docs/capabilities/cli/v") and words in f
               for f in findings(checked)), findings(checked)


def test_a_loop_of_parents_is_an_error_at_each(tcw, demo):
    obj(demo, "capabilities", "a", name="A", Status="Missing",
        parent="demo.capabilities/b")
    obj(demo, "capabilities", "b", name="B", Status="Missing",
        parent="demo.capabilities/a")
    checked = tcw(["validate"], demo)
    assert checked.code == 1
    loops = [f for f in findings(checked) if "parent forms a loop" in f]
    assert [f.split(":")[1].strip() for f in loops] == ["docs/capabilities/a",
                                                        "docs/capabilities/b"], loops


# -- AC 15 ------------------------------------------------------------------------

@pytest.fixture
def pair(tmp_path):
    app = project(tmp_path, "app", work={})
    core = project(tmp_path, "core", work={})
    connect_projects(app, "parent", "core", inherit="none")
    write_manifest(app, {"core": "../core"})
    return app, core


def test_a_parent_in_another_project(tcw, pair):
    app, core = pair
    obj(core, "taxonomy", "payment", name="Payment")
    obj(app, "taxonomy", "refund", name="Refund", parent="core.taxonomy/payment")
    assert tcw(["validate"], app).code == 0
    shutil.rmtree(store(core, "taxonomy") / "payment")
    checked = tcw(["validate"], app)
    assert checked.code == 1
    assert any("dangling parent ref 'core.taxonomy/payment'" in f
               for f in findings(checked)), findings(checked)


def test_a_parent_in_a_project_not_on_this_machine_is_unresolved(tcw, pair):
    app, core = pair
    obj(app, "taxonomy", "refund", name="Refund", parent="core.taxonomy/payment")
    shutil.rmtree(core)
    checked = tcw(["validate"], app)
    assert checked.code == 0, checked
    assert any(f.startswith("unresolved:") and "core.taxonomy/payment" in f
               for f in findings(checked)), findings(checked)


# -- choice 9 ---------------------------------------------------------------------

def test_a_term_whose_parent_is_another_projects_is_made_at_the_root(tcw, pair):
    app, core = pair
    obj(core, "taxonomy", "payment", name="Payment")
    added = tcw(["taxonomy", "add", "X", "--parent", "core.taxonomy/payment"], app)
    assert (added.code, added.out) == (0, "app.taxonomy/x\n"), added
    assert state(app, "taxonomy", "x")["parent"] == "core.taxonomy/payment"
    assert [line for line in added.err.splitlines() if "not nested" in line] == [
        "not nested: core.taxonomy/payment belongs to project 'core', so the "
        "term's folder is made at the top of this project's taxonomy folder"]
    flat = tcw(["taxonomy", "add", "Z", "--parent", "core.taxonomy/payment", "--flat"],
               app)
    assert (flat.code, flat.out) == (0, "app.taxonomy/z\n"), flat
    assert "not nested" not in flat.err
    before = snapshot(app)
    missing = tcw(["taxonomy", "add", "Y", "--parent", "core.taxonomy/nope"], app)
    assert missing.code == 4
    assert snapshot(app) == before


def test_a_capability_whose_parent_is_another_projects_is_made_at_its_path(tcw, pair):
    app, core = pair
    obj(core, "capabilities", "pay/card", name="Card", Status="Missing")
    added = tcw(["capabilities", "add", "cli/w", "--parent", "core.capabilities/pay/card"],
                app)
    assert (added.code, added.out) == (0, "app.capabilities/cli/w\n"), added
    assert state(app, "capabilities", "cli/w")["parent"] == "core.capabilities/pay/card"
    assert [line for line in added.err.splitlines() if "not nested" in line] == [
        "not nested: core.capabilities/pay/card belongs to project 'core', so the "
        "capability's folder is made at cli/w, the path as given"]


def test_an_inherited_parent_is_not_nested_and_says_so(tcw, tmp_path):
    from tests.test_capabilities_rm import federated
    base, child = federated(tmp_path)
    before = snapshot(base)
    added = tcw(["capabilities", "add", "cli/w", "--parent",
                 "base.capabilities/auth/login"], child)
    assert (added.code, added.out) == (0, "child.capabilities/cli/w\n"), added
    assert state(child, "capabilities", "cli/w")["parent"] == \
        "base.capabilities/auth/login"
    assert "not nested: base.capabilities/auth/login belongs to project 'base'" \
        in added.err
    assert snapshot(base) == before


def test_an_inherited_term_parent_is_not_nested_and_says_so(tcw, tmp_path):
    base, child = inheriting_pair(tmp_path)
    added = tcw(["taxonomy", "add", "Refund", "--parent", "payment"], child)
    assert (added.code, added.out) == (0, "child.taxonomy/refund\n"), added
    assert state(child, "taxonomy", "refund")["parent"] == "base.taxonomy/payment"
    assert "not nested: base.taxonomy/payment belongs to project 'base'" in added.err


def test_an_inherited_parent_with_an_override_here_holds_the_folder(tcw, tmp_path):
    """TCW-118 decision 5: this project's own override at the parent's path
    is a capability of its own, so the folder goes inside it, as taxonomy
    does."""
    from tests.test_capabilities_rm import federated, write_cap
    base, child = federated(tmp_path)
    write_cap(child, "auth/login", complete=False, Status="Omitted")
    for parent, leaf in (("base.capabilities/auth/login", "w"), ("auth/login", "v")):
        added = tcw(["capabilities", "add", leaf, "--parent", parent], child)
        assert (added.code, added.out) == (0, f"child.capabilities/auth/login/{leaf}\n"), \
            added
        assert "not nested" not in added.err
        assert "warning" not in added.err, added.err


def test_a_path_under_an_inherited_parent_is_not_called_unnested(tcw, tmp_path):
    from tests.test_capabilities_rm import federated
    base, child = federated(tmp_path)
    added = tcw(["capabilities", "add", "auth/login/w", "--parent", "auth/login"], child)
    assert (added.code, added.out) == (0, "child.capabilities/auth/login/w\n"), added
    assert "not nested" not in added.err


def test_a_refused_add_says_nothing_about_nesting(tcw, tmp_path):
    from tests.test_capabilities_rm import federated, write_cap
    base, child = federated(tmp_path)
    write_cap(child, "cli/w", Status="Missing")
    refused = tcw(["capabilities", "add", "cli/w", "--parent",
                   "base.capabilities/auth/login"], child)
    assert refused.code == 3, refused
    assert "not nested" not in refused.err


def inheriting_pair(tmp_path):
    child = project(tmp_path, "child", work={})
    base = project(tmp_path, "base", work={})
    connect_projects(child, "parent", "base", inherit=["taxonomy"])
    write_manifest(child, {"base": "../base"})
    obj(base, "taxonomy", "payment", name="Payment")
    return base, child


def test_a_term_override_inside_an_inherited_parent_says_nothing_about_nesting(
        tcw, tmp_path):
    base, child = inheriting_pair(tmp_path)
    obj(base, "taxonomy", "payment/card", name="Card", parent="base.taxonomy/payment")
    added = tcw(["taxonomy", "add", "Card", "--parent", "payment"], child,
                stdin="Our own card.\n")
    assert (added.code, added.out) == (0, "child.taxonomy/payment/card\n"), added
    assert "overrides base.taxonomy/payment/card" in added.err
    assert "not nested" not in added.err


@pytest.mark.parametrize("named", ["payment", "base.taxonomy/payment"])
def test_an_inherited_term_overridden_here_holds_the_folder(tcw, tmp_path, named):
    base, child = inheriting_pair(tmp_path)
    obj(child, "taxonomy", "payment", name="Our payment")
    added = tcw(["taxonomy", "add", "Refund", "--parent", named], child)
    assert (added.code, added.out) == (0, "child.taxonomy/payment/refund\n"), added
    assert "not nested" not in added.err


def test_a_refused_term_says_nothing_about_nesting(tcw, tmp_path):
    base, child = inheriting_pair(tmp_path)
    obj(child, "taxonomy", "refund", name="Refund")
    refused = tcw(["taxonomy", "add", "Refund", "--parent", "payment"], child)
    assert refused.code == 3, refused
    assert "not nested" not in refused.err


# -- choice 3 ---------------------------------------------------------------------

def test_the_parent_of_an_inherited_capability_is_written_into_the_override(tcw, tmp_path):
    """TCW-112 Design 4.2 replaces TCW-111's interim refusal: `parent` is a
    field of the override like any other, so it is written into the child's
    own object at the same path, and `base` is left alone."""
    from tests.test_capabilities_rm import federated, write_cap
    base, child = federated(tmp_path)
    write_cap(child, "cli/x", Status="Supported")
    before = snapshot(base)
    found = tcw(["capabilities", "set", "base.capabilities/auth/login", "--parent",
                 "cli/x", "--status", "Omitted"], child)
    assert found.code == 0, found
    written = state(child, "capabilities", "auth/login")
    assert written == {"parent": "child.capabilities/cli/x", "Status": "Omitted"}
    assert snapshot(base) == before


# -- AC 12 for the tree stores ----------------------------------------------------

def test_a_nested_term_with_no_parent_warns(tcw, demo):
    obj(demo, "taxonomy", "invoice", name="Invoice")
    obj(demo, "taxonomy", "invoice/refund", name="Refund")
    checked = tcw(["validate"], demo)
    assert (checked.code, findings(checked)) == (0, [
        "warning: docs/taxonomy/invoice/refund/tcw-taxonomy.yaml: "
        "demo.taxonomy/invoice/refund sits in the folder of demo.taxonomy/invoice, but "
        "its parent is not set; parent: decides (set it with `tcw taxonomy set "
        "invoice/refund --parent invoice`, or move the folder)"])


def test_a_term_in_an_organising_folder_does_not_warn(tcw, demo):
    obj(demo, "taxonomy", "group/refund", name="Refund", parent="demo.taxonomy/other")
    obj(demo, "taxonomy", "other", name="Other")
    assert (tcw(["validate"], demo).code, findings(tcw(["validate"], demo))) == (0, [])
