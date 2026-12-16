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


# ── Windows, simulated: these run on macOS and Linux CI too (review round 3,
# finding 3). Each input holds `\`, as a Windows path does, and each would
# keep it if the conversion it checks were removed.

@pytest.fixture
def on_windows(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")


def test_shown_writes_a_relative_path_with_slashes(on_windows, tmp_path, monkeypatch):
    from tcw.output import shown
    monkeypatch.chdir(tmp_path)
    assert shown("docs\\work\\x") == "docs/work/x"


def test_a_state_file_problem_names_its_file_with_slashes(on_windows):
    from tcw.errors import StateFileProblem
    assert str(StateFileProblem("docs\\work\\a\\tcw-work-item.yaml", "x")) == \
        "docs/work/a/tcw-work-item.yaml: x"


def test_an_unreadable_record_keeps_its_key_as_written(on_windows):
    """The path is converted; the key is text the file holds, not a path
    (review round 3, low)."""
    from tcw.work.fs_backend import Unreadable
    assert str(Unreadable(Path("docs\\work\\a"), "k\\y", "x")) == "docs/work/a (k\\y): x"


def test_a_yaml_error_names_its_file_with_slashes(on_windows):
    import yaml
    from tcw.store.yaml_source import load
    with pytest.raises(yaml.YAMLError) as caught:
        load("a: [\n", "docs\\taxonomy\\x.yaml")
    assert "docs/taxonomy/x.yaml" in str(caught.value)
    assert "\\" not in str(caught.value)


def test_a_yaml_file_that_is_not_a_mapping_is_named_with_slashes(on_windows):
    from tcw.store.fs import NotAMapping, _load_yaml_text
    with pytest.raises(NotAMapping) as caught:
        _load_yaml_text("- 1\n", Path("docs\\x.yaml"))
    assert str(caught.value) == "docs/x.yaml: expected a mapping, found list"


def test_a_migrate_report_and_blocker_name_their_place_with_slashes(on_windows):
    from tcw.migrate.model import Blocker, Report
    assert Report("A1", "docs\\a.md", "t").where == "docs/a.md"
    assert Blocker("B1", "docs\\a.md", "why").where == "docs/a.md"


def test_validate_drops_the_config_file_name_in_its_message_once(on_windows):
    """A config error's text starts with the file, written with `/`; the
    finding gives that file as `where`, so the message drops it."""
    from tcw.validate import _config_message
    root = Path("C:\\p")
    error = ValueError(f"{path_text(root / '.tcw' / 'tcw-config.yaml')}: no good")
    assert _config_message(error, root) == "no good"
