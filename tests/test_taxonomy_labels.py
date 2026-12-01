"""Labels on taxonomy terms (TCW-179): reading, validating, writing,
filtering, and the flat view's `labels-by-project`. "AC n" is the spec's
acceptance criterion n.

The family fixture is `core` (the parent) and `demo` (its child, which
inherits core's taxonomy), built by `tests/inherit.py`."""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import pytest
import yaml

from tcw.cli import main
from tcw.store.fs import init
from tests.inherit import demo_inheriting_core, entry
from tests.statefiles import TAXONOMY_STATE, write_state
from tests.work.projects import make_project


@pytest.fixture
def project(tmp_path):
    root = make_project(tmp_path, "fx")
    init(["taxonomy"], root, "fx")
    return root


@pytest.fixture
def run(monkeypatch, capsys):
    def run(root, *argv, stdin=""):
        monkeypatch.chdir(root)
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
        try:
            code = main(list(argv))
        except SystemExit as stop:
            code = stop.code
        captured = capsys.readouterr()
        return code, captured.out, captured.err
    return run


def term_file(root: Path, path: str) -> Path:
    return root / "docs" / "taxonomy" / path / TAXONOMY_STATE


def write_term(root: Path, path: str, **meta) -> Path:
    """A term of this project's own, written by hand, with a description."""
    folder = root / "docs" / "taxonomy" / path
    folder.mkdir(parents=True, exist_ok=True)
    state = write_state(folder / TAXONOMY_STATE, yaml.safe_dump(
        {"name": path.rsplit("/", 1)[-1].title(), "kind": "Vocabulary", **meta},
        sort_keys=False))
    (folder / "description.md").write_text(f"About {path}.\n")
    return state


def listed(run, root, *argv) -> dict:
    code, out, err = run(root, "taxonomy", "list", "--json", *argv)
    assert code == 0, err
    return json.loads(out)


# -- reading (step 3) ------------------------------------------------------------


def test_ac11_every_list_and_search_record_has_labels(project, run):
    write_term(project, "invoice", labels={"tier": "core", "audience": "public"})
    write_term(project, "payment")
    data = listed(run, project)
    assert data["schema"] == 2
    by_id = {t["full-id"]: t for t in data["terms"]}
    assert by_id["fx.taxonomy/invoice"]["labels"] == {"audience": "public", "tier": "core"}
    assert list(by_id["fx.taxonomy/invoice"]["labels"]) == ["audience", "tier"]
    assert by_id["fx.taxonomy/payment"]["labels"] == {}
    assert list(by_id["fx.taxonomy/invoice"])[:6] == [
        "full-id", "owner", "parent", "overrides", "name", "kind"]
    assert list(by_id["fx.taxonomy/invoice"])[6] == "labels"
    code, out, _ = run(project, "taxonomy", "search", "About", "--json")
    assert code == 0
    assert all("labels" in t for t in json.loads(out)["terms"])


def test_ac1_show_json_has_labels_after_kind(project, run):
    write_term(project, "invoice", labels={"audience": "public"})
    code, out, _ = run(project, "taxonomy", "show", "invoice", "--json")
    term = json.loads(out)["term"]
    keys = list(term)
    assert keys[keys.index("kind") + 1] == "labels"
    assert term["labels"] == {"audience": "public"}


def test_ac12_show_text_prints_labels_in_key_order(project, run):
    write_term(project, "invoice", labels={"tier": "core", "audience": "internal"})
    write_term(project, "payment")
    out = run(project, "taxonomy", "show", "invoice")[1].splitlines()
    at = out.index("kind: Vocabulary")
    assert out[at + 1:at + 4] == ["labels:", "  audience: internal", "  tier: core"]
    assert not any(line.startswith("labels") for line in
                   run(project, "taxonomy", "show", "payment")[1].splitlines())


def test_a_null_label_in_a_term_of_its_own_is_not_shown(project, run):
    write_term(project, "invoice", labels={"audience": "public", "tier": None})
    data = json.loads(run(project, "taxonomy", "show", "invoice", "--json")[1])
    assert data["term"]["labels"] == {"audience": "public"}


# -- validation (step 4) ---------------------------------------------------------


@pytest.mark.parametrize("raw,words", [
    ("labels: [a]\n", "mapping"),
    ("labels: {Bad: x}\n", "lowercase"),
    ("labels: {a: 3}\n", "quote"),
    ("labels: {a: \"\"}\n", "empty"),
    ("labels: {a: \"x\\ny\"}\n", "line"),
    ("labels: {a: yes}\n", "quote"),
])
def test_ac13_validate_reports_a_bad_label_naming_the_state_file(project, run, raw, words):
    state = write_term(project, "invoice")
    write_state(state, state.read_text() + raw)
    code, out, err = run(project, "validate")
    text = out + err
    assert code != 0, text
    problem = [line for line in text.splitlines() if "label" in line]
    assert problem and words in " ".join(problem), text
    assert any("invoice" in line and TAXONOMY_STATE in line for line in problem), text


def test_ac13_a_null_label_is_not_an_error(project, run):
    write_term(project, "invoice", labels={"a": None, "b": "x"})
    code, out, err = run(project, "validate")
    assert "label" not in out + err, out + err


def test_ac24_a_malformed_parent_label_is_reported_there_and_the_child_still_lists(
        tmp_path, run):
    demo = demo_inheriting_core(tmp_path)
    core = tmp_path / "core"
    state = term_file(core, "shared")
    write_state(state, state.read_text() + "labels: [a]\n")
    code, out, err = run(core, "validate")
    assert code != 0 and "label" in out + err
    data = listed(run, demo, "--scope", "up")
    shared = next(t for t in data["terms"] if t["full-id"] == "core.taxonomy/shared")
    assert shared["labels"] == {}
    write_state(state, state.read_text().replace("labels: [a]\n", "labels: {a: 3, b: x}\n"))
    data = listed(run, demo, "--scope", "up")
    shared = next(t for t in data["terms"] if t["full-id"] == "core.taxonomy/shared")
    assert shared["labels"] == {"b": "x"}


# -- the write target, shared with capabilities (step 5) -------------------------


def family_with_stranger(tmp_path: Path) -> tuple[Path, Path, Path]:
    """`demo` inheriting from `core`, plus `other`, a project `demo` knows of
    (its manifest places it) but does not inherit from. Returns the roots."""
    from tests.inherit import _repo
    from tests.projectfiles import write_config, write_manifest
    demo = demo_inheriting_core(tmp_path)
    other = _repo(tmp_path, "other")
    entry(other, "taxonomy", "shared")
    write_config(other, "id: other\n")
    write_manifest(demo, {"core": "../core", "other": "../other"})
    return tmp_path / "core", demo, other


def test_taxonomy_override_target_follows_the_capabilities_rule(tmp_path):
    from tcw.errors import NotFound, Refused
    from tcw.ids import FullId
    from tcw.store.fs import FsTaxonomyStore
    core, demo, other = family_with_stranger(tmp_path)
    st = FsTaxonomyStore.open(demo)
    own = FullId("demo", "taxonomy", "term")
    assert st.override_target("term") == own
    assert st.override_target("demo.taxonomy/term") == own
    assert st.override_target("shared") == FullId("demo", "taxonomy", "shared")
    assert st.override_target("core.taxonomy/shared") == FullId("demo", "taxonomy", "shared")
    with pytest.raises(Refused):
        st.override_target("other.taxonomy/shared")
    with pytest.raises(NotFound):
        st.override_target("demo.taxonomy/shared")
    with pytest.raises(NotFound):
        st.override_target("nothing-here")


# -- writing: the store and the CLI (steps 6, 7) ---------------------------------


def state_of(path: Path) -> dict:
    """A state file's mapping, without the version line every writer adds."""
    data = yaml.safe_load(path.read_text())
    data.pop("tcw-version", None)
    return data


def test_ac1_add_with_labels_writes_them(project, run):
    code, out, err = run(project, "taxonomy", "add", "Invoice", "--label",
                         "audience=public", "--label", "tier=core", stdin="Owed.\n")
    assert (code, out) == (0, "fx.taxonomy/invoice\n"), err
    assert state_of(term_file(project, "invoice"))["labels"] == {
        "audience": "public", "tier": "core"}


@pytest.mark.parametrize("bad", [["--label", "audience"], ["--label", "Bad_Key=x"],
                                 ["--label", "a="], ["--label", "a=1", "--label", "a=2"]])
def test_add_refuses_a_bad_label_and_writes_nothing(project, run, bad):
    code, out, err = run(project, "taxonomy", "add", "Invoice", *bad)
    assert code == 2, err
    assert "unrecognized" not in err and "invalid choice" not in err, err
    assert not (project / "docs" / "taxonomy" / "invoice").exists()


def test_ac2_set_changes_only_the_keys_given(project, run):
    write_term(project, "invoice", labels={"audience": "public", "tier": "core"})
    code, out, err = run(project, "taxonomy", "set", "invoice", "--label",
                         "audience=internal")
    assert (code, out) == (0, ""), err
    assert "invoice" in err and TAXONOMY_STATE in err
    assert state_of(term_file(project, "invoice"))["labels"] == {
        "audience": "internal", "tier": "core"}


def test_ac3_clearing_writes_null_and_a_second_clear_changes_nothing(project, run):
    write_term(project, "invoice", labels={"audience": "public", "tier": "core"})
    assert run(project, "taxonomy", "set", "invoice", "--label", "tier=")[0] == 0
    assert state_of(term_file(project, "invoice"))["labels"] == {
        "audience": "public", "tier": None}
    data = json.loads(run(project, "taxonomy", "show", "invoice", "--json")[1])
    assert data["term"]["labels"] == {"audience": "public"}
    before = term_file(project, "invoice").read_bytes()
    code, out, err = run(project, "taxonomy", "set", "invoice", "--label", "tier=")
    assert (code, out) == (0, "")
    assert "no label changed" in err and "wrote" not in err
    assert term_file(project, "invoice").read_bytes() == before


@pytest.mark.parametrize("argv", [
    [], ["--label", "tier"], ["--label", "Bad_Key=x"], ["--label", "a=x\ny"],
    ["--label", "a=1", "--label", "a=2"]])
def test_ac4_set_refuses_and_leaves_the_file_unchanged(project, run, argv):
    state = write_term(project, "invoice", labels={"tier": "core"})
    before = state.read_bytes()
    code, out, err = run(project, "taxonomy", "set", "invoice", *argv)
    assert code == 2, err
    assert "unrecognized" not in err and "invalid choice" not in err, err
    assert state.read_bytes() == before


def test_set_keeps_a_hand_written_bad_entry_for_validate_to_report(project, run):
    state = write_term(project, "invoice")
    write_state(state, state.read_text() + "labels: {a: 3}\n")
    assert run(project, "taxonomy", "set", "invoice", "--label", "b=x")[0] == 0
    assert state_of(state)["labels"] == {"a": 3, "b": "x"}


def test_set_refuses_labels_that_are_not_a_mapping(project, run):
    state = write_term(project, "invoice")
    write_state(state, state.read_text() + "labels: [a]\n")
    before = state.read_bytes()
    code, _, err = run(project, "taxonomy", "set", "invoice", "--label", "b=x")
    assert code == 2 and "labels" in err
    assert state.read_bytes() == before


def test_ac5_set_through_a_parents_identifier_writes_the_childs_override(tmp_path, run):
    core, demo, other = family_with_stranger(tmp_path)
    core_state = term_file(core, "shared")
    before = core_state.read_bytes()
    code, out, err = run(demo, "taxonomy", "set", "core.taxonomy/shared", "--label", "a=b")
    assert (code, out) == (0, ""), err
    assert state_of(term_file(demo, "shared")) == {"labels": {"a": "b"}}
    assert core_state.read_bytes() == before
    other_before = term_file(other, "shared").read_bytes()
    code, _, err = run(demo, "taxonomy", "set", "other.taxonomy/shared", "--label", "a=b")
    assert code == 3, err
    assert term_file(other, "shared").read_bytes() == other_before
    code, _, err = run(demo, "taxonomy", "set", "demo.taxonomy/nothing-here",
                       "--label", "a=b")
    assert code == 4, err


def labelled_core_family(tmp_path: Path) -> tuple[Path, Path]:
    demo = demo_inheriting_core(tmp_path)
    core = tmp_path / "core"
    state = term_file(core, "shared")
    write_state(state, state.read_text() + "labels: {audience: public, tier: core}\n")
    return core, demo


def test_ac6_relabelling_an_inherited_term_writes_an_override_key_by_key(tmp_path, run):
    core, demo = labelled_core_family(tmp_path)
    code, _, err = run(demo, "taxonomy", "set", "shared", "--label", "audience=internal")
    assert code == 0, err
    assert state_of(term_file(demo, "shared")) == {"labels": {"audience": "internal"}}
    data = json.loads(run(demo, "taxonomy", "show", "shared", "--scope", "up", "--json")[1])
    assert data["term"]["labels"] == {"audience": "internal", "tier": "core"}
    assert run(demo, "taxonomy", "set", "shared", "--label", "tier=")[0] == 0
    assert state_of(term_file(demo, "shared"))["labels"] == {
        "audience": "internal", "tier": None}
    data = json.loads(run(demo, "taxonomy", "show", "shared", "--scope", "up", "--json")[1])
    assert data["term"]["labels"] == {"audience": "internal"}


def test_an_override_emptied_of_labels_stays_and_validates(tmp_path, run):
    core, demo = labelled_core_family(tmp_path)
    run(demo, "taxonomy", "set", "shared", "--label", "audience=internal")
    run(demo, "taxonomy", "set", "shared", "--label", "audience=")
    assert term_file(demo, "shared").exists()
    code, out, err = run(demo, "validate")
    assert "shared" not in out + err or code == 0, out + err


def test_ac25_add_at_an_inherited_path_keeps_only_labels_that_differ(tmp_path, run):
    core, demo = labelled_core_family(tmp_path)
    code, _, err = run(demo, "taxonomy", "add", "Shared", "--label", "audience=public")
    assert code == 3, err
    assert not term_file(demo, "shared").exists()
    code, _, err = run(demo, "taxonomy", "add", "Shared", "--label", "audience=public",
                       "--label", "tier=edge")
    assert code == 0, err
    assert state_of(term_file(demo, "shared"))["labels"] == {"tier": "edge"}


def test_ac27_removing_the_override_brings_back_the_parents_labels(tmp_path, run):
    core, demo = labelled_core_family(tmp_path)
    run(demo, "taxonomy", "set", "shared", "--label", "audience=internal")
    assert run(demo, "taxonomy", "rm", "shared")[0] == 0
    data = json.loads(run(demo, "taxonomy", "show", "shared", "--scope", "up", "--json")[1])
    assert data["term"]["labels"] == {"audience": "public", "tier": "core"}


def test_ac14_update_term_keeps_labels_and_writes_labels_in_one_write(project):
    from tcw.errors import UsageError
    from tcw.store.fs import FsTaxonomyStore
    state = write_term(project, "invoice", labels={"audience": "public"})
    st = FsTaxonomyStore.open(project)
    detail = st.get_term_detail("invoice")
    st.update_term("invoice", name="Bill", core_revision=detail.core_revision)
    assert state_of(state)["labels"] == {"audience": "public"}
    assert state_of(state)["name"] == "Bill"
    before = state.read_bytes()
    detail = st.get_term_detail("invoice")
    with pytest.raises(UsageError):
        st.update_term("invoice", name="Other", labels={"Bad": "x"},
                       core_revision=detail.core_revision)
    assert state.read_bytes() == before
    st.update_term("invoice", labels={"audience": None, "team": "billing"},
                   core_revision=detail.core_revision)
    assert state_of(state)["labels"] == {"audience": None, "team": "billing"}


# -- the filter and the flat view (step 8) ---------------------------------------


def three_terms(project: Path) -> None:
    write_term(project, "pub", labels={"audience": "public", "tier": "core"})
    write_term(project, "intern", labels={"audience": "internal"})
    write_term(project, "plain")


def ids(run, root, *argv, command="list") -> list[str]:
    code, out, err = run(root, "taxonomy", command, *argv)
    assert code == 0, err
    return [line.rsplit("/", 1)[-1] for line in out.splitlines()]


@pytest.mark.parametrize("argv,kept", [
    (["--label", "audience=public"], ["pub"]),
    (["--label", "audience!=public"], ["intern", "plain"]),
    (["--label", "audience"], ["intern", "pub"]),
    (["--label", "audience=public", "--label", "tier=core"], ["pub"]),
    (["--label", "audience=internal", "--label", "tier=core"], []),
    (["--label", "audience=public", "--label", "audience=internal"], ["intern", "pub"]),
])
def test_ac7_list_and_search_filter_on_labels(project, run, argv, kept):
    three_terms(project)
    assert sorted(ids(run, project, *argv)) == kept
    assert sorted(ids(run, project, "About", *argv, command="search")) == kept


@pytest.mark.parametrize("bad", ["", "=x", "a=", "a!=", "Bad_Key"])
def test_ac8_a_malformed_filter_exits_2_before_any_store_is_read(project, run, monkeypatch,
                                                                bad):
    import tcw.taxonomy.cli as cli

    def never(*_a, **_k):
        raise AssertionError("a store was read")
    monkeypatch.setattr(cli, "covered_for", never)
    for command in (["list"], ["search", "x"]):
        code, out, err = run(project, "taxonomy", *command, "--label", bad)
        assert (code, out) == (2, ""), err
        assert "a store was read" not in err
        assert "unrecognized" not in err and "--label" in err, err


def flat_family(tmp_path: Path) -> tuple[Path, Path]:
    """core's `shared` is public; demo overrides it as internal, and owns
    `refund`, internal."""
    core, demo = labelled_core_family(tmp_path)
    term_file(demo, "shared").parent.mkdir(parents=True, exist_ok=True)
    write_state(term_file(demo, "shared"), "labels: {audience: internal}\n")
    write_term(demo, "refund", labels={"audience": "internal"})
    return core, demo


def test_ac9_the_flat_view_carries_each_projects_labels(tmp_path, run):
    core, demo = flat_family(tmp_path)
    whole = listed(run, core, "--scope", "down")
    rows = [t for t in whole["terms"] if t["full-id"].endswith("/shared")]
    assert len(rows) == 1
    row = rows[0]
    assert row["labels"] == {"audience": "public", "tier": "core"}
    assert row["labels-by-project"] == [
        {"project": "core", "full-id": "core.taxonomy/shared",
         "labels": {"audience": "public", "tier": "core"}},
        {"project": "demo", "full-id": "demo.taxonomy/shared",
         "labels": {"audience": "internal", "tier": "core"}}]
    internal = listed(run, core, "--scope", "down", "--label", "audience=internal")
    assert sorted(t["full-id"] for t in internal["terms"]) == [
        "core.taxonomy/shared", "demo.taxonomy/refund"]
    public = listed(run, core, "--scope", "down", "--label", "audience=public")
    assert [t["full-id"] for t in public["terms"]] == ["core.taxonomy/shared"]
    assert public["projects"] == whole["projects"] == internal["projects"]
    shown = run(core, "taxonomy", "show", "shared", "--scope", "down")[1].splitlines()
    at = shown.index("labels by project:")
    assert shown[at + 1].startswith("  core:") and "public" in shown[at + 1]
    assert shown[at + 2].startswith("  demo:") and "internal" in shown[at + 2]
    data = json.loads(run(core, "taxonomy", "show", "core.taxonomy/shared", "--scope",
                          "down", "--json")[1])
    assert len(data["term"]["labels-by-project"]) == 2


def test_ac9_under_all_an_override_and_its_ancestor_carry_no_labels_by_project(tmp_path,
                                                                             run):
    core, demo = flat_family(tmp_path)
    data = listed(run, demo, "--scope", "all")
    row = next(t for t in data["terms"] if t["full-id"].endswith("/shared"))
    assert row["full-id"] == "demo.taxonomy/shared"
    assert "labels-by-project" not in row
    assert row["labels"] == {"audience": "internal", "tier": "core"}


def test_a_row_with_one_member_carries_no_labels_by_project(tmp_path, run):
    core, demo = flat_family(tmp_path)
    row = next(t for t in listed(run, core, "--scope", "down")["terms"]
               if t["full-id"] == "demo.taxonomy/refund")
    assert "labels-by-project" not in row


def test_ac16_capability_records_never_carry_labels(tmp_path, run):
    core, demo = flat_family(tmp_path)
    entry(demo, "capabilities", "cli/y", Status="Partial")   # overrides core's cli/y
    code, out, err = run(core, "capabilities", "list", "--scope", "down", "--json")
    assert code == 0, err
    for record in json.loads(out)["capabilities"]:
        assert "labels" not in record and "labels-by-project" not in record
    code, out, err = run(core, "capabilities", "show", "cli/y", "--scope", "down",
                         "--json")
    assert code == 0, err
    record = json.loads(out)["capability"]
    assert "labels" not in record and "labels-by-project" not in record
    assert "labels" not in record["fields"]


def test_ac10_the_filter_does_not_hide_links(project, run):
    write_term(project, "intern", labels={"audience": "internal"})
    write_term(project, "pub", labels={"audience": "public"},
               relatesTo=["fx.taxonomy/intern"], parent="fx.taxonomy/intern")
    data = listed(run, project, "--label", "audience=public")
    assert [t["full-id"] for t in data["terms"]] == ["fx.taxonomy/pub"]
    assert data["terms"][0]["parent"] == "fx.taxonomy/intern"
    shown = json.loads(run(project, "taxonomy", "show", "pub", "--json")[1])["term"]
    assert shown["relatesTo"] == ["fx.taxonomy/intern"]


def test_ac26_view_warnings_follow_the_kept_rows(tmp_path, run):
    """Two parents that each declare `clash` give the child a clash warning
    for it; a filter that drops `clash` drops the warning with it."""
    from tests.inherit import _repo
    from tests.projectfiles import write_config, write_manifest
    a, b, child = (_repo(tmp_path, n) for n in ("pa", "pb", "kid"))
    entry(a, "taxonomy", "clash")
    entry(b, "taxonomy", "clash")
    entry(child, "taxonomy", "mine", labels={"audience": "public"})
    write_config(a, "id: pa\n")
    write_config(b, "id: pb\n")
    write_config(child, "id: kid\nparents:\n- pa\n- pb\n")
    write_manifest(child, {"pa": "../pa", "pb": "../pb"})
    code, _, err = run(child, "taxonomy", "list", "--scope", "up")
    assert code == 0 and "clash" in err, err
    code, out, err = run(child, "taxonomy", "list", "--scope", "up", "--label",
                         "audience=public")
    assert code == 0 and out.strip().endswith("/mine")
    assert "clash" not in err, err


def test_own_scope_with_no_view_matches_an_override_on_its_own_labels(tmp_path, run):
    import shutil
    core, demo = labelled_core_family(tmp_path)
    run(demo, "taxonomy", "set", "shared", "--label", "team=billing")
    shutil.rmtree(core)
    code, out, err = run(demo, "taxonomy", "list", "--label", "team=billing")
    assert code == 0, err
    assert out.strip() == "demo.taxonomy/shared"
    code, out, err = run(demo, "taxonomy", "list", "--label", "audience=public")
    assert "shared" not in out


def test_a_set_that_changes_no_label_leaves_a_hand_written_file_alone(project, run):
    """Review finding 3: "no change" is judged on what the labels say, so a
    file written in YAML's inline style is not rewritten."""
    state = write_term(project, "invoice")
    write_state(state, state.read_text() + "labels: {a: b}\n")
    before = state.read_bytes()
    code, out, err = run(project, "taxonomy", "set", "invoice", "--label", "a=b")
    assert (code, out) == (0, "")
    assert "no label changed" in err and "wrote" not in err
    assert state.read_bytes() == before
