"""How a path is spelled in text written for a person (TCW-229): with `/` on
every system, so Windows says what macOS and Linux say."""

from __future__ import annotations

import dataclasses
import subprocess
import sys
from pathlib import Path

import pytest

from tcw.findings import Finding
from tcw.output import path_text

windows = pytest.mark.skipif(sys.platform != "win32", reason="what Windows prints")


def test_on_windows_a_backslash_in_a_path_is_written_as_a_slash(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    assert path_text("docs\\work\\a") == "docs/work/a"
    assert path_text("C:\\Users\\x\\.tcw\\tcw-config.yaml") == "C:/Users/x/.tcw/tcw-config.yaml"


def test_elsewhere_a_backslash_is_part_of_the_name(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    assert path_text("odd\\name") == "odd\\name"
    assert path_text(Path("docs") / "work") == str(Path("docs") / "work")


def test_a_finding_names_its_file_with_slashes_on_windows(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    finding = Finding("error", "docs\\taxonomy\\config.yaml:3", "no longer read")
    assert finding.where == "docs/taxonomy/config.yaml:3"
    again = dataclasses.replace(finding, where="a\\b.md")
    assert again.where == "a/b.md"


def test_a_finding_keeps_a_backslash_off_windows(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    assert Finding("error", "odd\\name.md", "m").where == "odd\\name.md"


def _validate(root):
    return subprocess.run([sys.executable, "-m", "tcw.cli", "validate"], cwd=root,
                          capture_output=True, text=True, encoding="utf-8",
                          stdin=subprocess.DEVNULL)


def _project(root):
    from tcw.project_files import version_line
    (root / ".tcw").mkdir()
    (root / ".tcw" / "tcw-config.yaml").write_text(version_line() + "id: p\n",
                                                   encoding="utf-8")


@windows
def test_a_finding_built_from_a_relative_path_has_slashes(tmp_path):
    """A retired file's finding is built relative to the project."""
    _project(tmp_path)
    (tmp_path / "docs" / "taxonomy").mkdir(parents=True)
    (tmp_path / "docs" / "taxonomy" / "config.yaml").write_text("x: 1\n", encoding="utf-8")
    shown = (done := _validate(tmp_path)).stdout + done.stderr
    assert "error: docs/taxonomy/config.yaml: no longer read" in shown, shown
    assert "docs\\taxonomy" not in shown, shown


@windows
def test_a_finding_built_from_an_absolute_path_is_named_relative_to_the_project(tmp_path):
    """A folder that is not an item is found by its absolute path
    (`str(entry)`); `validate` names it relative to the project, with `/`,
    as on macOS and Linux, never as `C:/...` or `C:\\...`."""
    _project(tmp_path)
    folder = tmp_path / "docs" / "work" / "not-an-item"
    folder.mkdir(parents=True)
    (folder / "tcw-work-item.yaml").write_text("stage: inbox\n", encoding="utf-8")
    shown = (done := _validate(tmp_path)).stdout + done.stderr
    assert "error: docs/work/not-an-item: is not an item folder" in shown, shown
    assert str(tmp_path) not in shown and tmp_path.as_posix() not in shown, shown


def test_a_config_error_loses_the_file_name_its_finding_gives(tmp_path, monkeypatch):
    """TCW-229 review round 1, finding 5: `validate` strips the configuration
    file's name from an error's text, however that name was spelled."""
    from tcw.output import path_text
    from tcw.project_files import SENTINEL
    from tcw.validate import _config_message
    monkeypatch.setattr(sys, "platform", "win32")
    root = tmp_path / "p"
    for named in (path_text(root / SENTINEL), str(root / SENTINEL)):
        assert _config_message(ValueError(f"{named}: id: missing"), root) == "id: missing"
