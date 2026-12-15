"""`tcw capabilities` on the output contract (TCW-73 Design 1, 2, 4, 5.5, 8.6;
AC 8, 9, 10, 15, 16).

stdout carries the product, stderr names every file changed, each failure
exits with its class's code, and the retired `Planning doc` and `Tracker`
fields are refused on write and reported by the check.
"""

import io
import json
import sys

import pytest

from tcw.cli import main
from tcw.store.fs import FsCapabilitiesStore, FsTaxonomyStore, init
from tests.work.projects import make_project
from tests.projectfiles import config_file, write_config_file, write_manifest
from tests.statefiles import write_state, CAPABILITY_STATE


@pytest.fixture
def project(tmp_path):
    root = make_project(tmp_path, "fx")
    init(["taxonomy", "capabilities"], root, "fx")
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


@pytest.fixture
def thing(project, run):
    assert run(project, "capabilities", "add", "ns/do-a-thing")[0] == 0
    return project


def test_add_prints_the_path_and_names_its_files(project, run):
    code, out, err = run(project, "capabilities", "add", "ns/do-a-thing", stdin="Body.\n")
    assert (code, out) == (0, "fx.capabilities/ns/do-a-thing\n")
    assert "wrote docs/capabilities/ns/do-a-thing/tcw-capability.yaml" in err.splitlines()
    assert "Body." in FsCapabilitiesStore.open(project).get_view("ns/do-a-thing").body


def test_set_prints_nothing(thing, run):
    code, out, err = run(thing, "capabilities", "set", "ns/do-a-thing",
                         "--status", "Supported")
    assert (code, out) == (0, "")
    assert err.splitlines() == ["wrote docs/capabilities/ns/do-a-thing/tcw-capability.yaml"]
    assert FsCapabilitiesStore.open(thing).get_view("ns/do-a-thing").status == "Supported"


def test_an_unknown_subject_is_a_usage_error(thing, run):
    assert run(thing, "capabilities", "set", "ns/do-a-thing",
               "--field", "Subject=nosuch")[0] == 2


def test_a_comma_in_a_field_value_sets_a_list(thing, run):
    taxonomy = FsTaxonomyStore.open(thing)
    taxonomy.add("A")
    taxonomy.add("B")
    code, _, err = run(thing, "capabilities", "set", "ns/do-a-thing", "--field", "Subject=a,b")
    assert code == 0, err
    assert "Subject: fx.taxonomy/a, fx.taxonomy/b" in \
        run(thing, "capabilities", "show", "ns/do-a-thing")[1]


@pytest.mark.parametrize("fields", [
    ["--field", "Status=Supported", "--field", "Status=Missing"],
    ["--status", "Supported", "--field", "Status=Missing"],
    ["--field", "Status"],
    ["--field", "Planning doc=x"],
    ["--field", "Tracker=x"],
    [],
])
def test_bad_fields_are_usage_errors(thing, run, fields):
    code, out, _ = run(thing, "capabilities", "set", "ns/do-a-thing", *fields)
    assert (code, out) == (2, "")


def test_reset_of_a_local_capability_is_refused(thing, run):
    assert run(thing, "capabilities", "reset", "ns/do-a-thing")[0] == 3


def test_show_of_nothing_is_not_found(project, run):
    code, out, err = run(project, "capabilities", "show", "nosuch")
    assert (code, out) == (4, "")
    assert err.startswith("tcw capabilities show: ")


def test_rm_names_each_file_it_removed(thing, run):
    """And the organising folder `ns/`, which the removal left empty."""
    code, out, err = run(thing, "capabilities", "rm", "ns/do-a-thing")
    assert (code, out) == (0, "")
    assert sorted(err.splitlines()) == [
        "removed docs/capabilities/ns",
        "removed docs/capabilities/ns/do-a-thing/description.md",
        "removed docs/capabilities/ns/do-a-thing/tcw-capability.yaml"]


def test_list_and_search_print_one_path_per_line(thing, run):
    run(thing, "capabilities", "add", "ns/other", stdin="findme\n")
    both = "fx.capabilities/ns/do-a-thing\nfx.capabilities/ns/other\n"
    assert run(thing, "capabilities", "list")[1] == both
    assert run(thing, "capabilities", "list")[1] == both
    assert run(thing, "capabilities", "search", "findme")[1] == "fx.capabilities/ns/other\n"
    data = json.loads(run(thing, "capabilities", "list", "--json")[1])
    assert data["schema"] == 2
    assert data["capabilities"][0] == {"full-id": "fx.capabilities/ns/do-a-thing",
                                       "owner": "fx", "parent": None,
                                       "overrides": None,
                                       "name": "Do A Thing", "status": "Missing"}
    shown = json.loads(run(thing, "capabilities", "show", "ns/do-a-thing", "--json")[1])
    assert shown["capability"]["fields"]["Status"] == "Missing"


def test_a_record_carrying_a_retired_field_is_a_check_error(thing):
    meta = thing / "docs" / "capabilities" / "ns" / "do-a-thing" / CAPABILITY_STATE
    write_state(meta, meta.read_text() + "Planning doc: docs/plan/x.md\nTracker: X-1\n")
    findings = FsCapabilitiesStore.open(thing).check()
    retired = [f for f in findings
               if "docs/upgrading/migration-guide-2.8-to-3.0.0.md" in f.message]
    assert not [f for f in findings if "docs/migration-guide-2.8-to-3.0.0.md" in f.message], findings
    assert {f.severity for f in retired} == {"error"} and len(retired) == 2, findings


@pytest.mark.parametrize("argv", [
    ["capabilities", "ns/do-a-thing"], ["capabilities", "init"], ["capabilities", "check"],
    ["capabilities", "list", "--local-only"], ["capabilities", "add", "ns/x", "-s", "Missing"],
    ["capabilities", "extends", "base", "--rm"]])
def test_removed_spellings(thing, run, argv):
    assert run(thing, *argv)[0] == 2


# -- reset refuses what is nested under the override (pre-freeze clean-up, C1) -------------


@pytest.fixture
def overridden(tmp_path, project, run):
    """`auth/login` inherited from `up`, overridden here, with a local
    capability added under the override's folder."""
    import yaml
    up = make_project(tmp_path, "up")
    init(["taxonomy", "capabilities"], up, "up")
    assert run(up, "capabilities", "add", "auth/login")[0] == 0
    path = config_file(project)
    document = yaml.safe_load(path.read_text())
    document["parents"] = [{"id": "up", "inherit": ["capabilities"]}]
    write_config_file(path, yaml.safe_dump(document))
    write_manifest(project, {"up": "../up"})
    assert run(project, "capabilities", "set", "auth/login", "--status", "Missing")[0] == 0
    store = FsCapabilitiesStore.open(project)
    folder = store.root / "auth" / "login"          # the override is at the same path
    nested = folder.relative_to(store.root).as_posix() + "/nested"
    assert run(project, "capabilities", "add", nested)[0] == 0
    return project, folder, store.root / nested


def test_reset_refuses_a_capability_nested_under_the_override(overridden, run):
    project, folder, nested = overridden
    code, out, err = run(project, "capabilities", "reset", "auth/login")
    assert (code, out) == (3, ""), err
    store_root = FsCapabilitiesStore.open(project).root
    assert f"nested under its override: {nested.relative_to(store_root).as_posix()}" in err
    assert "`tcw capabilities rm`" in err and "`tcw capabilities reset`" in err
    assert (folder / CAPABILITY_STATE).is_file() and (nested / CAPABILITY_STATE).is_file()


def test_reset_goes_ahead_once_the_nested_capability_is_gone(overridden, run):
    project, folder, nested = overridden
    store_root = FsCapabilitiesStore.open(project).root
    assert run(project, "capabilities", "rm",
               nested.relative_to(store_root).as_posix())[0] == 0
    code, _, err = run(project, "capabilities", "reset", "auth/login")
    assert code == 0, err
    assert not folder.exists()


# -- TCW-198: `add --field`, and a status that requires a field ----------------------


def _state(root, path):
    from tests.statefiles import read_state
    return read_state(root / "docs" / "capabilities" / path / CAPABILITY_STATE)


def _assert_refused_leaving_nothing(root, result, *, message, folder):
    code, out, err = result
    assert (code, out) == (2, "")
    assert message in err
    assert not (root / "docs" / "capabilities" / folder).exists()
    # The record is never written, so nothing is named as written either.
    assert "wrote " not in err


def test_add_partial_without_gaps_is_refused(project, run):
    result = run(project, "capabilities", "add", "area/thing", "A thing", "--status", "Partial")
    _assert_refused_leaving_nothing(project, result, message="Partial requires Gaps",
                                    folder="area")
    assert "--field 'Gaps=" in result[2]


def test_add_blocked_without_blocked_by_is_refused(project, run):
    result = run(project, "capabilities", "add", "area/b", "--status", "Blocked")
    _assert_refused_leaving_nothing(project, result, message="Blocked requires Blocked by",
                                    folder="area/b")
    assert "--field 'Blocked by=" in result[2]


def test_add_partial_and_blocked_with_their_fields_pass_validate(project, run):
    code, out, _ = run(project, "capabilities", "add", "area/thing", "A thing",
                       "--status", "Partial", "--field", "Gaps=Only in English")
    assert (code, out) == (0, "fx.capabilities/area/thing\n")
    state = _state(project, "area/thing")
    assert (state["Status"], state["Gaps"]) == ("Partial", "Only in English")
    code, out, _ = run(project, "capabilities", "add", "area/b", "--status", "Blocked",
                       "--field", "Blocked by=area/thing")
    assert code == 0
    assert _state(project, "area/b")["Blocked by"] == "fx.capabilities/area/thing"
    code, out, err = run(project, "validate")
    assert code == 0, out + err
    assert "requires" not in out + err


def test_add_with_a_dangling_blocked_by_is_the_dangling_error(project, run):
    result = run(project, "capabilities", "add", "area/c", "--status", "Blocked",
                 "--field", "Blocked by=nowhere")
    _assert_refused_leaving_nothing(project, result,
                                    message="Blocked by → dangling identifier 'nowhere'",
                                    folder="area")
    assert "requires" not in result[2]


def test_add_with_an_empty_gaps_is_refused(project, run):
    result = run(project, "capabilities", "add", "area/d", "--status", "Partial",
                 "--field", "Gaps=")
    _assert_refused_leaving_nothing(project, result, message="Partial requires Gaps",
                                    folder="area")


def test_add_status_given_as_a_field(project, run):
    code, _, _ = run(project, "capabilities", "add", "area/e",
                     "--field", "Status=Partial", "--field", "Gaps=x")
    assert code == 0
    state = _state(project, "area/e")
    assert (state["Status"], state["Gaps"]) == ("Partial", "x")
    result = run(project, "capabilities", "add", "area/f", "--status", "Partial",
                 "--field", "Status=Supported")
    _assert_refused_leaving_nothing(project, result,
                                    message="field 'Status' given more than once",
                                    folder="area/f")


@pytest.mark.parametrize("argv, status", [
    ((), "Missing"),
    (("--status", "Missing"), "Missing"),
    (("--status", "Supported"), "Supported"),
    (("--status", "Omitted"), "Omitted"),
])
def test_add_other_statuses_are_unchanged(project, run, argv, status):
    code, out, _ = run(project, "capabilities", "add", "area/g", *argv)
    assert (code, out) == (0, "fx.capabilities/area/g\n")
    assert _state(project, "area/g")["Status"] == status


def test_add_takes_any_field(project, run):
    code, _, _ = run(project, "capabilities", "add", "area/h", "--status", "Supported",
                     "--field", "Priority=P1")
    assert code == 0 and _state(project, "area/h")["Priority"] == "P1"
    result = run(project, "capabilities", "add", "area/i", "--field", "Bogus=1")
    _assert_refused_leaving_nothing(project, result, message="unknown field 'Bogus'",
                                    folder="area/i")


def test_add_help_lists_field_and_the_default_status(run, project):
    code, out, _ = run(project, "capabilities", "add", "--help")
    assert code == 0
    assert "--field K=V" in out
    assert "default: Missing" in out
