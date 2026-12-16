"""`capabilities.procedures` and `taxonomy.procedures`, and the
`tcw capabilities procedure` and `tcw taxonomy procedure` commands that print
them (TCW-199). Each test names the spec's acceptance criterion it proves, and
each runs for both axes."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
import yaml

from tcw.work.passages import filter_backend
from tests.projectfiles import config_file, write_config_file, write_local_config
from tests.test_project_files_cli import personal_env, tcw
from tests.work.jira.conftest import jira_config
from tests.work.projects import connect, make_project

REPO = Path(__file__).resolve().parent.parent
AXES = ("capabilities", "taxonomy")


def _packaged(axis: str, backend: str | None = "filesystem") -> str:
    text = (REPO / "tcw" / axis / "procedures" / "create.md").read_text(encoding="utf-8")
    return filter_backend(text, backend).rstrip()


def _set(root: Path, **sections) -> None:
    """Merge top-level sections into the project's shared configuration."""
    path = config_file(root)
    document = yaml.safe_load(path.read_text()) or {}
    for key, value in sections.items():
        if isinstance(value, dict) and isinstance(document.get(key), dict):
            document[key].update(value)
        else:
            document[key] = value
    write_config_file(path, yaml.safe_dump(document, sort_keys=False))


def _create(root: Path, axis: str, bindings) -> None:
    _set(root, **{axis: {"procedures": {"create": bindings}}})


def _tree(root: Path) -> dict:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.parts}


@pytest.mark.parametrize("axis", AXES)
def test_c1_an_unconfigured_project_prints_tcws_text(tmp_path, axis):
    root = make_project(tmp_path, "app")
    r = tcw(root, axis, "procedure", "create")
    assert r.code == 0, r.err
    assert r.out == _packaged(axis) + "\n"
    assert r.err == ""


@pytest.mark.parametrize("axis", AXES)
def test_c2_outside_any_project_tcws_text_prints(tmp_path, axis):
    r = tcw(tmp_path, axis, "procedure", "create")
    assert r.code == 0, r.err
    assert r.out == _packaged(axis, None) + "\n"


@pytest.mark.parametrize("axis", AXES)
def test_c3_a_written_list_replaces_and_inherit_keeps_tcws_text(tmp_path, axis):
    root = make_project(tmp_path, "app")
    _create(root, axis, [{"blob": "HOUSE RULE"}])
    assert tcw(root, axis, "procedure", "create").out == "HOUSE RULE\n"
    _create(root, axis, [{"inherit": True}, {"blob": "HOUSE RULE"}])
    assert tcw(root, axis, "procedure", "create").out == \
        _packaged(axis) + "\n\nHOUSE RULE\n"


@pytest.mark.parametrize("axis", AXES)
def test_c4_file_and_generate_bindings_and_the_hook_axis(tmp_path, axis):
    root = make_project(tmp_path, "app")
    (root / "rules.md").write_text("FROM A FILE\n")
    (root / "gen.sh").write_text(
        'cat > payload.json\necho "$TCW_HOOK_ROLE $TCW_HOOK_ID $TCW_HOOK_AXIS"\n')
    _create(root, axis, [{"file": "rules.md"}, {"generate": "sh gen.sh"}])
    r = tcw(root, axis, "procedure", "create")
    assert r.code == 0, r.err
    assert r.out == f"FROM A FILE\n\nprocedure create {axis}\n"
    import json
    hook = json.loads((root / "payload.json").read_text())["hook"]
    assert hook["axis"] == axis and hook["id"] == "create"


def test_c4_a_work_procedures_script_sees_the_work_axis(tmp_path):
    root = make_project(tmp_path, "app")
    (root / "gen.sh").write_text('echo "$TCW_HOOK_AXIS"\n')
    _set(root, work={"procedures": {"search": [{"generate": "sh gen.sh"}]}})
    r = tcw(root, "work", "procedure", "search")
    assert r.code == 0, r.err
    assert r.out == "work\n"


@pytest.mark.parametrize("axis", AXES)
def test_c5_an_unknown_procedure_is_a_usage_error_naming_create(tmp_path, axis):
    root = make_project(tmp_path, "app")
    r = tcw(root, axis, "procedure", "nope")
    assert r.code == 2
    assert "expected one of create" in r.err
    assert r.out == ""


@pytest.mark.parametrize("axis", AXES)
def test_c6_dash_c_reads_the_named_projects_text(tmp_path, axis):
    here = make_project(tmp_path, "here")
    other = make_project(tmp_path, "other")
    _create(here, axis, [{"blob": "HERE"}])
    _create(other, axis, [{"blob": "OTHER"}])
    r = tcw(here, "-C", str(other), axis, "procedure", "create")
    assert r.code == 0, r.err
    assert r.out == "OTHER\n"


@pytest.mark.parametrize("axis", AXES)
def test_c7_personal_files_and_variables_set_the_list(tmp_path, axis):
    root = make_project(tmp_path, "app")
    env = personal_env(tmp_path)
    local = write_local_config(
        root, yaml.safe_dump({axis: {"procedures": {"create": [{"blob": "MINE"}]}}}))
    r = tcw(root, axis, "procedure", "create", env=env)
    assert r.code == 0, r.err
    assert r.out == "MINE\n"
    assert "note:" in r.err and "personal configuration" in r.err
    local.unlink()

    user = tmp_path / "xdg" / "tcw" / "config.yaml"
    write_config_file(user, yaml.safe_dump(
        {axis: {"procedures": {"create": [{"blob": "WIDE"}]}}}))
    r = tcw(root, axis, "procedure", "create", env=env)
    assert r.out == "WIDE\n", r.err
    user.unlink()

    variable = f"TCW_{axis.upper()}_PROCEDURES_CREATE__APP"
    r = tcw(root, axis, "procedure", "create",
            env={**env, variable: yaml.safe_dump([{"blob": "VAR"}])})
    assert r.out == "VAR\n", r.err


@pytest.mark.parametrize("axis", AXES)
def test_c8_a_parents_list_never_reaches_a_child(tmp_path, axis):
    parent = make_project(tmp_path, "core")
    child = make_project(tmp_path, "app")
    _create(parent, axis, [{"blob": "PARENT RULE"}])
    connect(child, parent, "parent", inherit="all")
    r = tcw(child, axis, "procedure", "create")
    assert r.code == 0, r.err
    assert r.out == _packaged(axis) + "\n"


@pytest.mark.parametrize("axis", AXES)
@pytest.mark.parametrize("bindings, words", [
    ("a string", "expected a list of bindings"),
    ([{"command": "true"}], "command"),
    ([{"blob": "X", "when": {"tags": ["bug"]}}], "takes no work item"),
    ([{"file": "../outside.md"}], "outside"),
])
def test_c9_a_malformed_list_is_reported_and_stops_other_commands(
        tmp_path, axis, bindings, words):
    root = make_project(tmp_path, "app")
    _create(root, axis, bindings)
    r = tcw(root, "validate")
    assert r.code != 0
    assert f"{axis}.procedures.create" in r.out + r.err
    assert words in r.out + r.err
    assert tcw(root, axis, "list").code == 1


@pytest.mark.parametrize("axis", AXES)
def test_c9_an_unknown_id_names_create(tmp_path, axis):
    root = make_project(tmp_path, "app")
    _set(root, **{axis: {"procedures": {"nope": [{"blob": "X"}]}}})
    r = tcw(root, "validate")
    assert r.code != 0
    assert f"{axis}.procedures.nope" in r.out + r.err
    assert "expected one of create" in r.out + r.err


@pytest.mark.parametrize("axis", AXES)
def test_c9_a_missing_file_passes_validate_and_fails_the_command(tmp_path, axis):
    root = make_project(tmp_path, "app")
    _create(root, axis, [{"file": "gone.md"}])
    assert tcw(root, "validate").code == 0
    r = tcw(root, axis, "procedure", "create")
    assert r.code == 1
    assert "gone.md" in r.err
    assert r.out == ""


@pytest.mark.parametrize("axis", AXES)
def test_c10_no_exec_lists_bindings_and_prints_nothing(tmp_path, axis):
    root = make_project(tmp_path, "app")
    _create(root, axis, [{"inherit": True}, {"blob": "X"}])
    r = tcw(root, axis, "procedure", "create", "--no-exec")
    assert r.code == 0, r.err
    assert r.out == ""
    assert "builtin" in r.err and "blob" in r.err


@pytest.mark.parametrize("axis", AXES)
def test_c11_nothing_is_written(tmp_path, axis):
    root = make_project(tmp_path, "app")
    _create(root, axis, [{"inherit": True}, {"blob": "X"}])
    before = _tree(root)
    assert tcw(root, axis, "procedure", "create").code == 0
    assert tcw(root, axis, "procedure", "create", "--no-exec").code == 0
    assert _tree(root) == before


@pytest.mark.parametrize("axis", AXES)
def test_c12_works_without_the_store_a_jira_connection_or_the_parent(tmp_path, axis):
    root = make_project(tmp_path, "app")
    _set(root, **{axis: {"repository": {"url": "https://example.invalid/records.git"},
                         "path": "../records-not-fetched"}})
    _create(root, axis, [{"blob": "RULE"}])
    _set(root, parents=["absent-parent"])
    r = tcw(root, axis, "procedure", "create")
    assert r.code == 0, r.err
    assert r.out == "RULE\n"

    jira = make_project(tmp_path, "jira-app", config=jira_config("jira-app"))
    _create(jira, axis, [{"blob": "RULE"}])
    r = tcw(jira, axis, "procedure", "create")
    assert r.code == 0, r.err
    assert r.out == "RULE\n"


@pytest.mark.parametrize("axis", AXES)
def test_c13_project_config_names_the_packaged_file(tmp_path, axis):
    root = make_project(tmp_path, "app")
    r = tcw(root, "project", "config")
    assert r.code == 0, r.err
    assert f"# tcw/{axis}/procedures/create.md" in r.out


# -- criterion 14: the packaged text is loaded, and its folder checked ---------


@pytest.mark.parametrize("axis", AXES)
@pytest.mark.parametrize("damage, words", [
    ("missing", "missing from the installed package"),
    ("empty", "is empty"),
    ("stray", "is not a built-in"),
])
def test_c14_the_loader_refuses_a_damaged_procedures_folder(
        tmp_path, monkeypatch, axis, damage, words):
    import shutil
    import tcw.work.resolve as resolve
    from tcw.work.resolve import ResolveError
    copy = tmp_path / axis
    shutil.copytree(REPO / "tcw" / axis / "procedures", copy / "procedures")
    target = copy / "procedures" / "create.md"
    if damage == "missing":
        target.unlink()
    elif damage == "empty":
        target.write_text("  \n")
    else:
        (copy / "procedures" / "extra.md").write_text("x\n")
    real = resolve.files
    monkeypatch.setattr(resolve, "files",
                        lambda pkg: copy if pkg == f"tcw.{axis}" else real(pkg))
    resolve.load_builtins.cache_clear()
    try:
        with pytest.raises(ResolveError) as e:
            resolve.load_builtins()
    finally:
        monkeypatch.undo()
        resolve.load_builtins.cache_clear()
    message = str(e.value)
    assert words in message
    assert f"tcw/{axis}/procedures/" in message


@pytest.mark.parametrize("axis", AXES)
def test_c14_the_packaged_text_is_loaded_for_each_axis(axis):
    from tcw.work.resolve import load_builtins
    assert set(load_builtins().axis_procedures[axis]) == {"create"}
