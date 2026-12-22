"""A leftover pre-2.5.0 store config file is reported, never read or touched.

Before 2.5.0 a tree store kept its `extends` in a file at its own root —
`config.yaml` for taxonomy, `.config.yaml` for capabilities. That file has not
been read since, and since TCW 4.0 a project inherits taxonomy and
capabilities from its parents (`parents:` in `.tcw/tcw-config.yaml`). A
project that upgraded without acting on the file silently lost every
inherited entry, with nothing pointing at the cause. `check` (and `tcw
validate`) now name the file and the fix; nothing parses, rewrites or deletes
it.
"""
import os
import shutil
from pathlib import Path

import pytest
import yaml

from tcw.cli import main
from tcw.store.fs import FsCapabilitiesStore, FsTaxonomyStore
from tcw.validate import ValidationTarget, validate

from nodeconfig import set_component_key
from test_validate import node
from tests.projectfiles import config_file, write_config_file, write_manifest
from tests.statefiles import write_state, CAPABILITY_STATE, TAXONOMY_STATE

LEFTOVER = {"taxonomy": "config.yaml", "capabilities": ".config.yaml"}
STORE = {"taxonomy": FsTaxonomyStore, "capabilities": FsCapabilitiesStore}
MARK = "no longer read"


def _write_term(root: Path, slug: str, *, tree: str = "docs/taxonomy") -> None:
    d = root / tree / slug
    d.mkdir(parents=True, exist_ok=True)
    write_state(d / TAXONOMY_STATE, yaml.safe_dump({"name": slug, "relatesTo": []}))
    (d / "description.md").write_text("")


def _write_cap(root: Path, path: str, *,
               tree: str = "docs/capabilities") -> None:
    d = root / tree / path
    d.mkdir(parents=True, exist_ok=True)
    write_state(d / CAPABILITY_STATE, yaml.safe_dump(
        {"name": path, "Status": "Supported"}, sort_keys=False))
    (d / "description.md").write_text("")


def _federated(tmp_path: Path) -> Path:
    """A consumer whose parent is `shared`, which has one term and one capability.

    The consumer already inherits both axes from `shared` through its
    `parents:` link, so the leftover file each test adds is the only thing
    left to act on.
    """
    shared = node(tmp_path, "shared", "shared", ["taxonomy", "capabilities"])
    _write_term(shared, "Argument")
    _write_cap(shared, "auth")
    consumer = node(tmp_path, "consumer", "consumer", ["taxonomy", "capabilities"])
    # `shared` is the consumer's parent, passing both axes; `shared` names
    # nothing.
    document = yaml.safe_load(config_file(consumer).read_text())
    document["parents"] = ["shared"]
    write_config_file(config_file(consumer), yaml.safe_dump(document, sort_keys=False))
    write_manifest(consumer, {"shared": "../shared"})
    _write_term(consumer, "Local")
    _write_cap(consumer, "local/thing")
    return consumer


def _leftover_lines(problems) -> list[str]:
    """The leftover lines among findings or printed lines, as text."""
    return [str(p) for p in problems if MARK in str(p)]


def _assert_one_leftover(problems, component: str, shown: str,
                         prefix: str = "error: ") -> str:
    """Exactly one leftover line for the file `shown`, naming the whole fix.

    `prefix` is what comes before the file: the finding's severity, and
    `[<project>] ` when `tcw validate` recurses. The message names
    `parents:` as where inheritance is configured, and never the removed
    `extends` key (TCW-112 Design 6.8, AC 36). `component` is the axis whose
    store holds the file; the file's path already tells the two apart.
    """
    lines = [p for p in _leftover_lines(problems) if f"{shown}: " in p]
    assert len(lines) == 1, problems
    line = lines[0]
    assert line.startswith(f"{prefix}{shown}: "), line
    assert "parents:" in line and ".tcw/tcw-config.yaml" in line, line
    assert "taxonomy and capabilities" in line, line
    assert "delete this file" in line, line
    assert "extends" not in line, line
    return line


# ── the store reports its own leftover ───────────────────────────────────────

@pytest.mark.parametrize("component", ["taxonomy", "capabilities"])
def test_a_leftover_at_the_default_location_is_reported_by_check(
        tmp_path, monkeypatch, capsys, component):
    consumer = _federated(tmp_path)
    name = LEFTOVER[component]
    (consumer / "docs" / component / name).write_text("extends:\n  - shared\n")

    _assert_one_leftover(STORE[component].open(consumer).check(), component,
                         f"docs/{component}/{name}")

    monkeypatch.chdir(consumer)
    assert main(["validate"]) == 1
    printed = capsys.readouterr()
    _assert_one_leftover(printed.out.splitlines(), component,
                         f"docs/{component}/{name}")


@pytest.mark.parametrize("component,moved", [
    ("taxonomy", "tax"), ("capabilities", "caps")])
def test_a_leftover_in_a_moved_store_is_reported_at_its_real_path(
        tmp_path, component, moved):
    consumer = _federated(tmp_path)
    shutil.move(str(consumer / "docs" / component), str(consumer / moved))
    set_component_key(consumer, component, "path", moved)
    (consumer / moved / LEFTOVER[component]).write_text("extends: [shared]\n")

    _assert_one_leftover(STORE[component].open(consumer).check(), component,
                         f"{moved}/{LEFTOVER[component]}")


@pytest.mark.parametrize("component", ["taxonomy", "capabilities"])
def test_a_leftover_outside_the_node_is_named_by_its_absolute_path(
        tmp_path, component):
    consumer = _federated(tmp_path)
    elsewhere = tmp_path / f"elsewhere-{component}"
    shutil.move(str(consumer / "docs" / component), str(elsewhere))
    set_component_key(consumer, component, "path", os.path.relpath(elsewhere, consumer))
    (elsewhere / LEFTOVER[component]).write_text("extends: [shared]\n")

    _assert_one_leftover(STORE[component].open(consumer).check(), component,
                         (elsewhere / LEFTOVER[component]).resolve().as_posix())


@pytest.mark.parametrize("component", ["taxonomy", "capabilities"])
@pytest.mark.parametrize("content", [
    "",
    "extends: []\n",
    "extends: [shared]\n",               # what the parents link already gives
    "extends: [unclosed\n",              # not YAML at all: never parsed
])
def test_the_leftover_is_reported_whatever_it_holds(
        tmp_path, component, content):
    consumer = _federated(tmp_path)
    (consumer / "docs" / component / LEFTOVER[component]).write_text(content)

    _assert_one_leftover(STORE[component].open(consumer).check(), component,
                         f"docs/{component}/{LEFTOVER[component]}")


def test_only_a_file_at_the_store_root_is_a_leftover(tmp_path):
    consumer = _federated(tmp_path)
    tax, caps = consumer / "docs" / "taxonomy", consumer / "docs" / "capabilities"
    # Inside a folder node: an ordinary file of that node.
    (tax / "Local" / "config.yaml").write_text("extends: [shared]\n")
    (caps / "local" / "thing" / ".config.yaml").write_text("extends: [shared]\n")
    (caps / "local" / "thing" / "config.yaml").write_text("extends: [shared]\n")
    # The other component's name at each root: never a file this store kept.
    (tax / ".config.yaml").write_text("extends: [shared]\n")
    (caps / "config.yaml").write_text("extends: [shared]\n")

    assert _leftover_lines(FsTaxonomyStore.open(consumer).check()) == []
    assert _leftover_lines(FsCapabilitiesStore.open(consumer).check()) == []


def test_a_directory_with_the_legacy_name_is_not_a_leftover(tmp_path):
    consumer = _federated(tmp_path)
    (consumer / "docs" / "taxonomy" / "config.yaml").mkdir()

    assert _leftover_lines(FsTaxonomyStore.open(consumer).check()) == []


@pytest.mark.parametrize("component,ident", [
    ("taxonomy", "Local"), ("capabilities", "local/thing")])
def test_a_check_scoped_to_one_object_leaves_the_leftover_out(
        tmp_path, component, ident):
    consumer = _federated(tmp_path)
    (consumer / "docs" / component / LEFTOVER[component]).write_text("extends: [shared]\n")
    st = STORE[component].open(consumer)

    assert _leftover_lines(st.check(identifier=ident)) == []
    assert len(_leftover_lines(st.check())) == 1        # the file is there


@pytest.mark.parametrize("component,inherited", [
    ("taxonomy", "shared.taxonomy/Argument"), ("capabilities", "shared.capabilities/auth")])
def test_following_the_message_makes_check_clean(tmp_path, component, inherited):
    consumer = _federated(tmp_path)
    leftover = consumer / "docs" / component / LEFTOVER[component]
    leftover.write_text("extends:\n  - shared\n")
    assert STORE[component].open(consumer).check() != []

    # The consumer already names `shared` under `parents:`, so the fix is
    # only to delete the file.
    leftover.unlink()

    st = STORE[component].open(consumer)
    assert st.check() == []
    assert inherited in {str(entry.full_id) for entry in st.list_all()}


def test_a_node_reached_through_a_symlink_still_gets_a_relative_path(tmp_path):
    """The store root is resolved when it opens, and so is the node root
    (`resolve_store`), so the two compare. Were only one resolved, a node
    opened through a symlinked ancestor would see its own file named by an
    absolute path."""
    consumer = _federated(tmp_path)
    (consumer / "docs" / "taxonomy" / "config.yaml").write_text("extends: [shared]\n")
    link = tmp_path / "via-link"
    link.symlink_to(tmp_path, target_is_directory=True)

    _assert_one_leftover(FsTaxonomyStore.open(link / "consumer").check(), "taxonomy",
                         "docs/taxonomy/config.yaml")


# ── `tcw validate` reports each leftover once per store ──────────────────────

def _check_prefix(component: str) -> str:
    return "error: "


def test_validate_reports_both_leftovers_once_each(tmp_path):
    consumer = _federated(tmp_path)
    for component, name in LEFTOVER.items():
        (consumer / "docs" / component / name).write_text("extends: [shared]\n")

    problems = validate(consumer)

    assert len(_leftover_lines(problems)) == 2, problems
    for component, name in LEFTOVER.items():
        _assert_one_leftover(problems, component, f"docs/{component}/{name}",
                             _check_prefix(component))


@pytest.mark.parametrize("keep_default_dir", [False, True])
def test_validate_reports_a_moved_stores_leftover_once(tmp_path, keep_default_dir):
    """Without `docs/taxonomy`, `validate` never runs the taxonomy check, so the
    leftover has to be reported directly. With an empty `docs/taxonomy` left
    behind, the check does run — on the moved store — and the direct report
    must then stay out of the way."""
    consumer = _federated(tmp_path)
    shutil.move(str(consumer / "docs" / "taxonomy"), str(consumer / "tax"))
    if keep_default_dir:
        (consumer / "docs" / "taxonomy").mkdir()
    set_component_key(consumer, "taxonomy", "path", "tax")
    (consumer / "tax" / "config.yaml").write_text("extends: [shared]\n")

    _assert_one_leftover(validate(consumer), "taxonomy", "tax/config.yaml",
                         _check_prefix("taxonomy"))


def test_validate_reports_a_leftover_outside_the_node_once(tmp_path):
    consumer = _federated(tmp_path)
    elsewhere = tmp_path / "elsewhere"
    shutil.move(str(consumer / "docs" / "capabilities"), str(elsewhere))
    set_component_key(consumer, "capabilities", "path",
                      os.path.relpath(elsewhere, consumer))
    (elsewhere / ".config.yaml").write_text("extends: [shared]\n")

    _assert_one_leftover(validate(consumer), "capabilities",
                         (elsewhere / ".config.yaml").resolve().as_posix(),
                         _check_prefix("capabilities"))


def test_an_unparseable_leftover_gets_both_its_parse_error_and_the_report(tmp_path):
    consumer = _federated(tmp_path)
    (consumer / "docs" / "taxonomy" / "config.yaml").write_text("extends: [unclosed\n")

    notes: list[str] = []
    problems = validate(consumer, notes=notes)

    assert not any("checks skipped" in n for n in notes), notes     # nothing reads it
    assert [p for p in problems if p.where == "docs/taxonomy/config.yaml"
            and MARK not in p.message], problems
    _assert_one_leftover(problems, "taxonomy", "docs/taxonomy/config.yaml",
                         _check_prefix("taxonomy"))


def test_a_yaml_error_elsewhere_does_not_hide_the_leftover(tmp_path):
    consumer = _federated(tmp_path)
    write_state(consumer / "docs" / "taxonomy" / "Local" / TAXONOMY_STATE, "name: [unclosed\n")
    (consumer / "docs" / "capabilities" / ".config.yaml").write_text("extends: [shared]\n")

    notes: list[str] = []
    problems = validate(consumer, notes=notes)

    assert any("checks skipped" in n for n in notes), notes
    _assert_one_leftover(problems, "capabilities", "docs/capabilities/.config.yaml",
                         _check_prefix("capabilities"))


def test_validate_in_the_project_that_holds_the_leftover_names_it(
        tmp_path, monkeypatch, capsys):
    """`validate` checks the current project only (TCW-73 Design 6), so the
    leftover in an inherited project is reported by that project's own run."""
    consumer = _federated(tmp_path)
    shared = tmp_path / "shared"
    (shared / "docs" / "taxonomy" / "config.yaml").write_text("extends: []\n")

    monkeypatch.chdir(consumer)
    main(["validate"])
    assert _leftover_lines(capsys.readouterr().out.splitlines()) == []
    monkeypatch.chdir(shared)
    assert main(["validate"]) == 1
    _assert_one_leftover(capsys.readouterr().out.splitlines(), "taxonomy",
                         "docs/taxonomy/config.yaml", _check_prefix("taxonomy"))


def test_a_moved_store_that_cannot_open_is_reported_once_instead(
        tmp_path, monkeypatch, capsys):
    """Opening the store refuses first when the project's own config still
    holds the removed `taxonomy.extends` key, so the store stops before any
    leftover could be looked for. `validate` did not run this store's check
    (no `docs/taxonomy`), so the open failure is its to report — once — and
    the leftover waits until that is fixed. The key is written here on
    purpose: its refusal is what stops the store from opening."""
    consumer = _federated(tmp_path)
    shutil.move(str(consumer / "docs" / "taxonomy"), str(consumer / "tax"))
    set_component_key(consumer, "taxonomy", "path", "tax")
    set_component_key(consumer, "taxonomy", "extends", ["shared"])
    (consumer / "tax" / "config.yaml").write_text("extends: [shared]\n")

    removed = "'taxonomy.extends' was removed in TCW 4.0"
    problems = validate(consumer)
    failures = [str(p) for p in problems if removed in str(p)]
    assert len(failures) == 1, problems
    assert failures[0].startswith("error: .tcw/tcw-config.yaml: "), failures
    # The finding names the config file once, as its place, not again with
    # its absolute path inside the message.
    assert str(consumer) not in failures[0], failures
    assert _leftover_lines(problems) == [], problems

    # A taxonomy command refuses too, says nothing about the leftover, and
    # names the removed key rather than sending the user to `tcw project new`.
    monkeypatch.chdir(consumer)
    assert main(["taxonomy", "list"]) == 1
    err = capsys.readouterr().err
    assert MARK not in err
    assert removed in err and "no taxonomy store here" not in err, err


@pytest.mark.parametrize("component,ident", [
    ("taxonomy", "Local"), ("capabilities", "local/thing")])
def test_validating_one_object_leaves_the_leftover_out(tmp_path, component, ident):
    """Both leftovers, so neither the target's own component nor the other one
    can slip in through `validate`'s direct report."""
    consumer = _federated(tmp_path)
    for other, name in LEFTOVER.items():
        (consumer / "docs" / other / name).write_text("extends: [shared]\n")

    assert _leftover_lines(validate(
        consumer, target=ValidationTarget(component, ident))) == []


def test_no_command_touches_the_leftover(tmp_path, monkeypatch, capsys):
    consumer = _federated(tmp_path)
    before = {}
    for component, name in LEFTOVER.items():
        path = consumer / "docs" / component / name
        write_config_file(path, b"# kept by hand\nextends:\n  - shared\n")
        before[path] = path.read_bytes()

    monkeypatch.chdir(consumer)
    for argv in (["taxonomy", "list"], ["capabilities", "list"], ["validate"]):
        main(argv)
    capsys.readouterr()

    assert {path: path.read_bytes() for path in before} == before
