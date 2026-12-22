import fnmatch
import http.client
import importlib.util
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "cut_version.py"


def _load():
    spec = importlib.util.spec_from_file_location("cut_version", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cv = _load()

GREEN = {"conclusion": "success", "headSha": "a" * 40, "url": "https://ci.test/1"}


@pytest.fixture(autouse=True)
def outside(monkeypatch):
    """What CI, the remote and PyPI answer, so that no test asks them. A value
    that is an exception is raised."""
    answers = {"last_run": GREEN, "pushed_tags": [], "released": set()}

    def answer(name):
        def given(root):
            if isinstance(answers[name], Exception):
                raise answers[name]
            return answers[name]
        return given
    for name in answers:
        monkeypatch.setattr(cv, name, answer(name))
    return answers


README = "# Upcoming entries\n\nDrafting guidance for whoever writes an entry.\n"


def make_repo(tmp_path: Path, version: str = "0.2.2", tagged: bool = True) -> Path:
    root = tmp_path / "repo"
    (root / ".claude-plugin").mkdir(parents=True)
    (root / ".codex-plugin").mkdir(parents=True)
    (root / "tcw").mkdir()
    (root / "docs" / "changelogs" / "upcoming").mkdir(parents=True)
    (root / "docs" / "release-notes" / "upcoming").mkdir(parents=True)
    (root / "pyproject.toml").write_text(f'[project]\nname = "tcw"\nversion = "{version}"\n')
    (root / "tcw" / "__init__.py").write_text(f'__version__ = "{version}"\n')
    (root / ".claude-plugin" / "plugin.json").write_text(f'{{\n  "version": "{version}"\n}}\n')
    (root / ".claude-plugin" / "marketplace.json").write_text(
        f'{{\n  "plugins": [\n    {{\n      "version": "{version}"\n    }}\n  ]\n}}\n')
    (root / ".codex-plugin" / "plugin.json").write_text(f'{{\n  "version": "{version}"\n}}\n')
    for kind in ("changelogs", "release-notes"):
        (root / f"docs/{kind}/upcoming/README.md").write_text(README)
    (root / "docs/changelogs/upcoming/a.md").write_text("## Added\n\n- changelog entry\n")
    (root / "docs/release-notes/upcoming/a.md").write_text("## Improvements\n\n- release note\n")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.name", "t"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "init"], check=True)
    if tagged:   # the current version was released, as on every branch but a new major's
        subprocess.run(["git", "-C", str(root), "tag", f"v{version}"], check=True)
    return root


def test_next_version_increments():
    assert cv.next_version("0.2.2", "patch") == "0.2.3"
    assert cv.next_version("0.2.2", "minor") == "0.3.0"
    assert cv.next_version("0.2.2", "major") == "1.0.0"
    assert cv.next_version("0.2.2", "1.5.0") == "1.5.0"      # explicit passthrough


@pytest.mark.parametrize("bump", ["bogus", "04.5.0", "4.05.0", "4.5.00"])
def test_next_version_invalid(bump):
    with pytest.raises(SystemExit):
        cv.next_version("0.2.2", bump)


def test_a_cut_writes_the_line_endings_git_keeps(tmp_path):
    """On Windows too, where git warned about each file the cut wrote."""
    root = make_repo(tmp_path, "0.2.2")
    cv.main(["patch"], root=root)
    for name in (*cv.VERSION_FILES, "docs/changelogs/v0.2.3.md", "docs/release-notes/v0.2.3.md"):
        assert b"\r" not in (root / name).read_bytes(), name


def test_current_version_reads_and_detects_drift(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    assert cv.current_version(root) == "0.2.2"
    (root / "tcw" / "__init__.py").write_text('__version__ = "9.9.9"\n')   # introduce drift
    with pytest.raises(SystemExit):
        cv.current_version(root)


def test_bump_files_updates_all_five(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    cv.bump_files(root, "0.2.2", "0.2.3")
    assert cv.current_version(root) == "0.2.3"


def _git_out(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args],
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _entries(root: Path, kind: str, files: dict[str, str]) -> None:
    """Replace the fixture's entry files in `docs/<kind>/upcoming/` with `files`."""
    folder = root / "docs" / kind / "upcoming"
    for p in folder.glob("*.md"):
        if p.name != "README.md":
            p.unlink()
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "entries"], check=True)


def _headings(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.startswith("## ")]


def _assert_cut_is_clean(root: Path, version: str) -> None:
    """Every entry file is gone, the guidance stays, and the cut is committed and tagged."""
    for kind in ("changelogs", "release-notes"):
        folder = root / "docs" / kind / "upcoming"
        assert sorted(p.name for p in folder.iterdir()) == ["README.md"]
        assert (folder / "README.md").read_text() == README
    head = _git_out(root, "rev-parse", "HEAD")
    for tag in (f"v{version}", f"tcw--v{version}"):
        assert _git_out(root, "rev-parse", f"{tag}^{{commit}}") == head
    assert _git_out(root, "log", "-1", "--pretty=%s").strip() == f"chore(release): cut v{version}"
    assert _git_out(root, "status", "--porcelain") == ""


def test_main_end_to_end(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    cv.main(["patch"], root=root)
    assert cv.current_version(root) == "0.2.3"
    assert (root / "docs/changelogs/v0.2.3.md").read_text() == "# v0.2.3\n\n## Added\n\n- changelog entry\n"
    assert (root / "docs/release-notes/v0.2.3.md").read_text() == "# v0.2.3\n\n## Improvements\n\n- release note\n"
    _assert_cut_is_clean(root, "0.2.3")


def test_combine_merges_sections_by_heading(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    _entries(root, "changelogs", {
        "a.md": "## Fixed\n\n- a fixed\n\n## Added\n\n- a added\n",
        "b.md": "## Added\n\n- b added\n\n## Security\n\n- b security\n",
    })
    cv.main(["patch"], root=root)
    shipped = (root / "docs/changelogs/v0.2.3.md").read_text()
    assert shipped.startswith("# v0.2.3\n")
    assert _headings(shipped) == ["## Added", "## Fixed", "## Security"]
    assert shipped.index("- a added") < shipped.index("- b added") < shipped.index("## Fixed")
    assert "Drafting guidance" not in shipped
    _assert_cut_is_clean(root, "0.2.3")


def test_combine_with_no_entries_ships_only_the_title(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    _entries(root, "changelogs", {})
    _entries(root, "release-notes", {})
    cv.main(["patch"], root=root)
    for kind in ("changelogs", "release-notes"):
        assert (root / f"docs/{kind}/v0.2.3.md").read_text() == "# v0.2.3\n"
    _assert_cut_is_clean(root, "0.2.3")


def test_subheadings_stay_under_their_section(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    _entries(root, "changelogs", {
        "a.md": "## Added\n\n- a added\n",
        "b.md": "## Added\n\n- b added\n\n### Detail\n\n- b detail\n\n## Fixed\n\n- b fixed\n",
    })
    cv.main(["patch"], root=root)
    shipped = (root / "docs/changelogs/v0.2.3.md").read_text()
    assert shipped.index("- b added") < shipped.index("### Detail") < shipped.index("## Fixed")


def test_release_notes_keep_first_appearance_order(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    _entries(root, "release-notes", {
        "a.md": "## Zeta\n\n- a zeta\n",
        "b.md": "## Alpha\n\n- b alpha\n\n## Zeta\n\n- b zeta\n",
    })
    cv.main(["patch"], root=root)
    shipped = (root / "docs/release-notes/v0.2.3.md").read_text()
    assert _headings(shipped) == ["## Zeta", "## Alpha"]
    assert shipped.index("- a zeta") < shipped.index("- b zeta") < shipped.index("## Alpha")


def test_release_notes_lead_with_upgrading(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    _entries(root, "release-notes", {
        "a.md": "## Zeta\n\n- a zeta\n",
        "b.md": "## Upgrading\n\n- b upgrading\n",
    })
    cv.main(["patch"], root=root)
    shipped = (root / "docs/release-notes/v0.2.3.md").read_text()
    assert _headings(shipped) == ["## Upgrading", "## Zeta"]


def test_text_before_the_first_heading_follows_the_title(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    _entries(root, "changelogs", {
        "a.md": "## Added\n\n- a added\n",
        "b.md": "A loose paragraph.\n",
    })
    cv.main(["patch"], root=root)
    shipped = (root / "docs/changelogs/v0.2.3.md").read_text()
    assert shipped.startswith("# v0.2.3\n\nA loose paragraph.\n")
    assert shipped.index("A loose paragraph.") < shipped.index("## Added")


def test_readme_guidance_never_ships(tmp_path):
    """The folder's README.md is addressed to whoever writes an entry, not to
    whoever reads the release, so the cut must neither ship nor consume it —
    the same reason the old rotation dropped the `upcoming.md` preamble."""
    root = make_repo(tmp_path, "0.2.2")
    cv.main(["minor"], root=root)
    for kind in ("changelogs", "release-notes"):
        assert "Drafting guidance" not in (root / f"docs/{kind}/v0.3.0.md").read_text()
    _assert_cut_is_clean(root, "0.3.0")


def test_a_missing_upcoming_folder_aborts_before_anything_changes(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    subprocess.run(["git", "-C", str(root), "rm", "-rqf", "docs/release-notes/upcoming"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "drop"], check=True)
    with pytest.raises(SystemExit, match="docs/release-notes/upcoming"):
        cv.main(["patch"], root=root)
    assert cv.current_version(root) == "0.2.2"
    assert _git_out(root, "status", "--porcelain") == ""


@pytest.mark.parametrize("state", ["edited", "untracked"])
def test_an_uncommitted_entry_ships_rather_than_breaking_the_cut(tmp_path, state):
    """`git rm` refuses a tracked file with local edits and an untracked one;
    the cut used to fail after rewriting the version files, leaving no commit."""
    root = make_repo(tmp_path, "0.2.2")
    folder = root / "docs/changelogs/upcoming"
    if state == "edited":
        (folder / "a.md").write_text("## Added\n\n- changelog entry\n- edited late\n")
    else:
        (folder / "b.md").write_text("## Fixed\n\n- written late\n")
    cv.main(["patch"], root=root)
    shipped = (root / "docs/changelogs/v0.2.3.md").read_text()
    assert ("- edited late" if state == "edited" else "- written late") in shipped
    _assert_cut_is_clean(root, "0.2.3")


def test_a_heading_with_no_entries_is_dropped(tmp_path):
    root = make_repo(tmp_path, "0.2.2")
    _entries(root, "changelogs", {
        "a.md": "## Added\n\n- a added\n\n## Changed\n\n## Fixed\n",
        "b.md": "## Fixed\n",
    })
    cv.main(["patch"], root=root)
    shipped = (root / "docs/changelogs/v0.2.3.md").read_text()
    assert _headings(shipped) == ["## Added"]


def test_files_the_cut_does_not_combine_are_named(tmp_path, capsys):
    root = make_repo(tmp_path, "0.2.2")
    folder = root / "docs/changelogs/upcoming"
    (folder / "note.txt").write_text("stray\n")
    (folder / "sub").mkdir()
    (folder / "sub" / "x.md").write_text("## Added\n\n- nested\n")
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-qm", "strays"], check=True)
    cv.main(["patch"], root=root)
    err = capsys.readouterr().err
    assert "docs/changelogs/upcoming/note.txt" in err
    assert "docs/changelogs/upcoming/sub" in err
    assert "- nested" not in (root / "docs/changelogs/v0.2.3.md").read_text()
    assert (folder / "note.txt").exists() and (folder / "sub" / "x.md").exists()


VERSION_FILE_NAMES = ("pyproject.toml", "tcw/__init__.py", ".claude-plugin/plugin.json",
                      ".claude-plugin/marketplace.json", ".codex-plugin/plugin.json")


def _state(root: Path) -> tuple[str, str, str]:
    return (_git_out(root, "rev-parse", "HEAD"), _git_out(root, "tag"),
            _git_out(root, "status", "--porcelain"))


def test_an_untagged_current_version_is_cut_by_name(tmp_path):
    """A major branch's files already record the version they write (4.0.0);
    naming that version cuts it without bumping anything."""
    root = make_repo(tmp_path, "4.0.0", tagged=False)
    before = {rel: (root / rel).read_bytes() for rel in VERSION_FILE_NAMES}
    assert cv.main(["4.0.0"], root=root) == 0
    assert cv.current_version(root) == "4.0.0"
    assert {rel: (root / rel).read_bytes() for rel in VERSION_FILE_NAMES} == before
    assert (root / "docs/changelogs/v4.0.0.md").exists()
    assert (root / "docs/release-notes/v4.0.0.md").exists()
    _assert_cut_is_clean(root, "4.0.0")


def test_a_tagged_current_version_is_refused(tmp_path):
    root = make_repo(tmp_path, "4.0.0")
    before = _state(root)
    with pytest.raises(SystemExit, match="v4.0.0 is already tagged"):
        cv.main(["4.0.0"], root=root)
    assert _state(root) == before


@pytest.mark.parametrize("bump", ["patch", "minor", "major"])
def test_a_relative_bump_is_refused_while_the_current_version_has_no_tag(tmp_path, bump):
    """A bump from an untagged version would skip that version altogether."""
    root = make_repo(tmp_path, "4.0.0", tagged=False)
    before = _state(root)
    with pytest.raises(SystemExit, match=r"cut_version\.py 4\.0\.0"):
        cv.main([bump], root=root)
    assert _state(root) == before


# -- what the person releasing should know (TCW-21) --------------------------------------


def test_check_has_nothing_to_report_and_changes_nothing(tmp_path, capsys, outside):
    root = make_repo(tmp_path)
    outside.update(pushed_tags=["v0.2.2"], released={"0.2.2"})
    before = _state(root)
    assert cv.main(["--check"], root=root) == 0
    assert capsys.readouterr().out == "nothing to report\n"
    assert _state(root) == before


def test_a_failed_run_is_named_by_the_check_and_by_a_cut(tmp_path, capsys, outside):
    root = make_repo(tmp_path)
    outside["last_run"] = {**GREEN, "conclusion": "failure", "url": "https://ci.test/7"}
    said = "the last finished CI run on main ended in failure, at aaaaaaaaa: https://ci.test/7"
    cv.main(["--check"], root=root)
    assert capsys.readouterr().out.splitlines() == [said]
    assert cv.main(["patch"], root=root) == 0
    assert capsys.readouterr().out.splitlines()[0] == f"notice: {said}"
    assert cv.current_version(root) == "0.2.3"


def test_a_pushed_tag_that_is_not_on_pypi_is_named(tmp_path, capsys, outside):
    root = make_repo(tmp_path)
    # v0.2.2 was made a moment ago; v0.2.1 is not in this checkout.
    outside.update(pushed_tags=["v0.2.2", "v0.2.1", "v0.2.0"], released={"0.2.0"})
    cv.main(["--check"], root=root)
    assert capsys.readouterr().out.splitlines() == [
        "pushed, and not on PyPI: v0.2.1",
        "not on PyPI yet, and tagged less than an hour ago, so perhaps still being "
        "published: v0.2.2"]


def test_what_could_not_be_asked_is_said_and_stops_no_cut(tmp_path, capsys, outside):
    root = make_repo(tmp_path)
    outside.update(last_run=OSError("`gh` is not installed"), released=OSError("no network"))
    assert cv.main(["patch"], root=root) == 0
    assert capsys.readouterr().out.splitlines()[:2] == [
        "notice: CI on main was not checked: `gh` is not installed",
        "notice: the version tags were not checked against PyPI: no network"]


def test_no_finished_run_is_said(tmp_path, capsys, outside):
    outside["last_run"] = None
    cv.main(["--check"], root=make_repo(tmp_path))
    assert capsys.readouterr().out.splitlines() == [
        "CI on main was not checked: no finished run was found"]


@pytest.mark.parametrize("error", [
    http.client.IncompleteRead(b"{"), http.client.BadStatusLine("x"), KeyError("releases"),
    TypeError("not subscriptable"), ValueError("no JSON")])
def test_no_answer_of_any_shape_stops_a_cut(tmp_path, capsys, outside, error):
    root = make_repo(tmp_path)
    outside.update(last_run=error, released=error)
    assert cv.main(["patch"], root=root) == 0
    ci, tags = capsys.readouterr().out.splitlines()[:2]
    assert ci.startswith("notice: CI on main was not checked: ")
    assert tags.startswith("notice: the version tags were not checked against PyPI: ")
    assert _git_out(root, "tag", "--list", "v0.2.3").strip() == "v0.2.3"


@pytest.mark.parametrize("error, reason", [
    (OSError("gh is not here"), "gh is not here"),
    (KeyError("url"), "the answer could not be read (KeyError)")])
def test_a_question_that_went_unanswered_says_why(tmp_path, capsys, outside, error, reason):
    outside.update(last_run=error, released=error)
    cv.main(["patch"], root=make_repo(tmp_path))
    for line in capsys.readouterr().out.splitlines()[:2]:
        assert line.endswith(f": {reason}"), line


def test_the_last_finished_run_on_main_is_asked_for(tmp_path, monkeypatch):
    """`gh` itself passes over a run still going and other branches."""
    script, asked = _load(), []
    monkeypatch.setattr(script, "_ask",
                        lambda root, *argv: asked.append(argv) or json.dumps([GREEN]))
    assert script.last_run(tmp_path) == GREEN
    [argv] = asked
    said = dict(zip(argv, argv[1:]))
    assert (said["--workflow"], said["--branch"], said["--status"]) == \
        ("test.yml", "main", "completed")
    monkeypatch.setattr(script, "_ask", lambda root, *argv: "[]")
    assert script.last_run(tmp_path) is None


def test_the_released_versions_are_those_pypi_lists(tmp_path, monkeypatch):
    script, asked = _load(), []

    def urlopen(url, timeout):
        asked.append((url, timeout))
        return io.BytesIO(b'{"info": {}, "releases": {"1.0.0": [], "1.1.0": []}}')
    monkeypatch.setattr(script.urllib.request, "urlopen", urlopen)
    assert script.released(make_repo(tmp_path)) == {"1.0.0", "1.1.0"}
    assert asked == [("https://pypi.org/pypi/tcw/json", script.ASK_SECONDS)]


def test_only_the_newest_ten_tags_are_looked_up(tmp_path, monkeypatch):
    script = _load()
    monkeypatch.setattr(script, "_ask", lambda root, *argv: "".join(
        f"{'a' * 40}\trefs/tags/v1.{n}.0\n" for n in range(12)))
    assert script.pushed_tags(tmp_path) == [f"v1.{n}.0" for n in range(11, 1, -1)]


def test_an_old_tag_is_not_called_recent(tmp_path, monkeypatch):
    root = make_repo(tmp_path)
    monkeypatch.setattr(cv.time, "time", lambda now=cv.time.time(): now + 2 * 3600)
    assert 3600 < cv._age(root, "v0.2.2") < 3 * 3600
    assert cv.PUBLISHING == 3600


def test_a_program_that_gives_no_answer_is_given_up(tmp_path, monkeypatch):
    monkeypatch.setattr(cv, "ASK_SECONDS", 0.2)
    with pytest.raises(OSError, match="gave no answer"):
        cv._ask(tmp_path, sys.executable, "-c", "import time; time.sleep(30)")


def test_a_cut_ends_by_naming_the_check(tmp_path, capsys):
    cv.main(["patch"], root=make_repo(tmp_path))
    assert "cut_version.py --check" in capsys.readouterr().out.splitlines()[-1]


def test_the_pushed_tags_are_the_remotes_newest_first(tmp_path):
    root = make_repo(tmp_path, version="0.9.0")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    subprocess.run(["git", "-C", str(root), "tag", "v0.10.0"], check=True)
    subprocess.run(["git", "-C", str(root), "tag", "tcw--v0.12.0"], check=True)
    subprocess.run(["git", "-C", str(root), "remote", "add", "origin", str(remote)],
                   check=True)
    subprocess.run(["git", "-C", str(root), "push", "-q", "origin", "v0.9.0", "v0.10.0",
                    "tcw--v0.12.0"], check=True)
    subprocess.run(["git", "-C", str(root), "tag", "v0.11.0"], check=True)   # only here
    assert _load().pushed_tags(root) == ["v0.10.0", "v0.9.0"]


def test_a_program_that_is_missing_or_fails_gives_its_reason(tmp_path):
    with pytest.raises(OSError, match="`no-such-program-here` is not installed"):
        cv._ask(tmp_path, "no-such-program-here")
    with pytest.raises(OSError, match="does not appear to be a git repository"):
        cv._ask(tmp_path, "git", "ls-remote", "--tags", "origin")


@pytest.mark.parametrize("argv", [[], ["patch", "--check"]])
def test_either_a_version_or_the_check_is_given(tmp_path, argv):
    with pytest.raises(SystemExit):
        cv.main(argv, root=make_repo(tmp_path))


@pytest.mark.parametrize("tag", ["v0.2.3", "tcw--v0.2.3"])
def test_a_cut_whose_tag_is_there_is_refused(tmp_path, tag):
    root = make_repo(tmp_path, "0.2.2")
    subprocess.run(["git", "-C", str(root), "tag", tag], check=True)
    before = _git_out(root, "rev-parse", "HEAD"), _git_out(root, "tag")
    with pytest.raises(SystemExit, match=f"there is a tag {tag} already"):
        cv.main(["patch"], root=root)
    assert (_git_out(root, "rev-parse", "HEAD"), _git_out(root, "tag")) == before
    assert _git_out(root, "status", "--porcelain") == ""


def test_a_cut_names_what_to_push(tmp_path, capfd):
    cv.main(["patch"], root=make_repo(tmp_path, "0.2.2"))
    out = capfd.readouterr().out
    assert "git push --atomic origin main v0.2.3 tcw--v0.2.3\n" in out
    assert "--tags" not in out


def test_the_plugin_tag_starts_no_release():
    """Claude Code looks for the plugin's own name in the tag, and the release
    workflow must take only the other tag for a release."""
    repo = SCRIPT.parent.parent
    name = json.loads((repo / ".claude-plugin/plugin.json").read_text())["name"]
    release, plugin = cv.release_tags("1.2.3")
    assert plugin == f"{name}--v1.2.3"
    workflow = (repo / ".github/workflows/release.yml").read_text(encoding="utf-8")
    patterns = json.loads(re.search(r"(?m)^ +tags: (\[.*\])$", workflow).group(1))
    assert [t for t in (release, plugin)
            if any(fnmatch.fnmatchcase(t, p) for p in patterns)] == [release]
