"""The `record-layout` setting (TCW-183 Design 1; AC 2 and AC 17): a shared,
top-level key of `.tcw/tcw-config.yaml` taking `state-file` (the default) or
`front-matter`, refused in personal files, set by no variable, and checked
by every command that opens a taxonomy or capabilities store."""

from __future__ import annotations

import pytest
import yaml

from tcw.project_files import version_line

from tests.recordlayout import layout_project, write_record
from tests.test_tree_inheritance import findings, home, tcw  # noqa: F401  (fixtures)

BAD_VALUE = "record-layout must be 'state-file' or 'front-matter'"


@pytest.mark.parametrize("argv", [("taxonomy", "list"), ("capabilities", "list"),
                                  ("validate",)])
@pytest.mark.parametrize("value", ["frontmatter", "[state-file]", "true"])
def test_ac2_another_value_is_an_error_naming_the_key_and_both_values(
        tmp_path, tcw, argv, value):
    app = layout_project(tmp_path, "app", layout=None, config=f"record-layout: {value}\n")
    ran = tcw(app, *argv)
    assert ran.code == 1, ran
    said = ran.out + ran.err
    assert BAD_VALUE in said, ran
    assert "Traceback" not in said
    if argv == ("validate",):
        lines = [line for line in findings(ran) if BAD_VALUE in line]
        assert lines and all(line.startswith("error: ") for line in lines), findings(ran)
        assert all(".tcw/tcw-config.yaml" in line for line in lines), lines


@pytest.mark.parametrize("layout", ["state-file", "front-matter"])
def test_ac2_each_of_the_two_values_is_accepted(tmp_path, tcw, layout):
    app = layout_project(tmp_path, "app", layout=layout)
    for argv in (("taxonomy", "list"), ("capabilities", "list")):
        ran = tcw(app, *argv)
        assert ran.code == 0, ran
        assert BAD_VALUE not in ran.err


def _personal(app) -> None:
    (app / ".tcw" / "tcw-config.local.yaml").write_text(
        version_line() + "record-layout: front-matter\n")


def test_ac2_the_personal_file_refuses_the_key_as_a_shared_key(tmp_path, tcw, monkeypatch):
    app = layout_project(tmp_path, "app", layout=None)
    _personal(app)
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    ran = tcw(app, "project", "config", "--origin")
    assert "record-layout" in ran.err and "shared key" in ran.err, ran


def test_ac2_a_command_refuses_the_personal_file_rather_than_read_by_it(
        tmp_path, tcw, monkeypatch):
    """A personal file naming the key stops a command with the shared-key
    message, as any shared key there does; nothing is read by it."""
    app = layout_project(tmp_path, "app", layout=None)
    write_record(app, "taxonomy", "invoice", layout="state-file", description="",
                 name="Invoice", kind="Vocabulary")
    _personal(app)
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    ran = tcw(app, "taxonomy", "list")
    assert ran.code == 1, ran
    assert "record-layout: a shared key; a personal file cannot set it" in ran.err, ran


def test_ac2_no_environment_variable_sets_it(tmp_path, tcw, monkeypatch):
    """TCW refuses the variable as it refuses one for any shared key, saying
    so, and reads no record by it."""
    app = layout_project(tmp_path, "app", layout=None)
    write_record(app, "taxonomy", "invoice", layout="state-file", description="",
                 name="Invoice", kind="Vocabulary")
    monkeypatch.setenv("TCW_RECORD_LAYOUT__APP", "front-matter")
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG", raising=False)
    ran = tcw(app, "taxonomy", "list")
    assert ran.code == 1, ran
    assert "record-layout is a shared key; an environment variable cannot set it" \
        in ran.err, ran
    assert "no configuration key is written" not in ran.err, ran
    assert ran.out == ""


def _effective(ran) -> dict:
    assert ran.code == 0, ran
    return yaml.safe_load(ran.out)


def test_ac17_project_config_shows_the_built_in_default(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout=None)
    assert _effective(tcw(app, "project", "config"))["record-layout"] == "state-file"
    origin = tcw(app, "project", "config", "--origin").out
    line = next(l for l in origin.splitlines() if l.startswith("record-layout:"))
    assert "state-file" in line and "built-in" in line, origin


def test_ac17_project_config_shows_the_value_and_the_project_as_its_source(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    assert _effective(tcw(app, "project", "config"))["record-layout"] == "front-matter"
    origin = tcw(app, "project", "config", "--origin").out
    line = next(l for l in origin.splitlines() if l.startswith("record-layout:"))
    assert "front-matter" in line and "project" in line and "built-in" not in line, origin
