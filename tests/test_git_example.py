"""The opt-in git example works (TCW-75 spec, acceptance criterion 5).

`.tcw/hooks/commit-item-after-move.sh` is the `post` hook a project
can copy to commit a work item's folder after TCW moves it. TCW itself never
changes git state; this script is the project's own. Each case runs it the
way the example binds it, `sh <script>`, with the three variables `advance`
sets and from the project root, which is where TCW runs a hook
(`tcw/work/hooks.py`), so the script's own `cd "$TCW_ITEM_PATH"` is what puts
it in the item folder. Every git call and the script run see no global or
system git configuration and no inherited `GIT_*` variable, so no setting of
the machine running the tests decides the outcome. The repositories are built
under `tmp_path`. The configuration guide shows
the script byte for byte, and its configuration loads and keeps TCW's own
instructions after the pull instruction.
"""

import os
import re
import subprocess
from pathlib import Path

import yaml

from tcw.config import load_config
from tcw.work.model import STAGES
from tests.projectfiles import write_config
from tests.statefiles import ITEM_STATE

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / ".tcw/hooks/commit-item-after-move.sh"


def _environment(**extra: str) -> dict[str, str]:
    """The environment with every inherited `GIT_*` variable removed and the
    global and system git configuration switched off."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", **extra)
    return env


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True, encoding="utf-8",
                          env=_environment()).stdout


def _repository(path: Path) -> Path:
    """A repository with one commit and its own identity, so no setting of
    the machine running the tests decides the outcome."""
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True,
                   env=_environment())
    _git(path, "config", "user.name", "Test")
    _git(path, "config", "user.email", "test@example.com")
    _git(path, "config", "commit.gpgsign", "false")
    (path / "README.md").write_text("start\n")
    (path / "docs/work/x").mkdir(parents=True)
    (path / f"docs/work/x/{ITEM_STATE}").write_text("title: x\n")
    _git(path, "add", "-A")
    _git(path, "commit", "-q", "-m", "start")
    return path


def _run(project: Path, item: Path) -> subprocess.CompletedProcess:
    """Run the script from `project`, the folder TCW runs a hook from."""
    env = _environment(TCW_ITEM_PATH=str(item), TCW_SLUG="demo/x",
                       TCW_STAGE="plan")
    return subprocess.run(["sh", str(SCRIPT)], env=env, cwd=project,
                          capture_output=True, text=True, encoding="utf-8")


def _commits(repo: Path) -> int:
    return int(_git(repo, "rev-list", "--count", "HEAD"))


def _last_commit_paths(repo: Path) -> list[str]:
    return _git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r",
                "HEAD").split()


def _status(repo: Path) -> list[str]:
    return _git(repo, "status", "--porcelain").splitlines()


def test_the_script_is_executable():
    assert os.access(SCRIPT, os.X_OK)


def test_a_change_in_the_item_folder_makes_one_commit_of_the_item_only(tmp_path):
    repo = _repository(tmp_path / "project")
    item = repo / "docs/work/x"
    (item / "plan").mkdir()
    (item / "plan/plan.md").write_text("the plan\n")
    (item / ITEM_STATE).write_text("title: x\nstage: plan\n")
    before = _commits(repo)
    result = _run(repo, item)
    assert result.returncode == 0, result.stderr
    assert _commits(repo) == before + 1
    paths = _last_commit_paths(repo)
    assert paths and all(p.startswith("docs/work/x/") for p in paths), paths
    assert _git(repo, "log", "-1", "--format=%s").strip() == "Move demo/x to plan"
    assert _status(repo) == []


def test_other_changes_staged_or_not_are_left_as_they_were(tmp_path):
    repo = _repository(tmp_path / "project")
    item = repo / "docs/work/x"
    (item / ITEM_STATE).write_text("title: x\nstage: plan\n")
    (repo / "staged.txt").write_text("staged\n")
    _git(repo, "add", "staged.txt")
    (repo / "README.md").write_text("changed, not staged\n")
    result = _run(repo, item)
    assert result.returncode == 0, result.stderr
    assert _last_commit_paths(repo) == [f"docs/work/x/{ITEM_STATE}"]
    status = _status(repo)
    assert "A  staged.txt" in status, status
    assert " M README.md" in status, status
    assert len(status) == 2, status


def test_no_change_makes_no_commit_and_succeeds(tmp_path):
    repo = _repository(tmp_path / "project")
    (repo / "README.md").write_text("changed elsewhere\n")
    before = _commits(repo)
    result = _run(repo, repo / "docs/work/x")
    assert result.returncode == 0, result.stderr
    assert _commits(repo) == before
    assert _status(repo) == [" M README.md"]


def test_an_item_in_a_nested_repository_is_committed_there(tmp_path):
    outer = _repository(tmp_path / "planning")
    inner = _repository(outer / "store")
    (outer / ".gitignore").write_text("store/\n")
    _git(outer, "add", ".gitignore")
    _git(outer, "commit", "-q", "-m", "ignore the store")
    item = inner / "docs/work/x"
    (item / ITEM_STATE).write_text("title: x\nstage: plan\n")
    (outer / "README.md").write_text("changed in the outer repository\n")
    outer_before, inner_before = _commits(outer), _commits(inner)
    result = _run(outer, item)
    assert result.returncode == 0, result.stderr
    assert _commits(inner) == inner_before + 1
    assert _last_commit_paths(inner) == [f"docs/work/x/{ITEM_STATE}"]
    assert _commits(outer) == outer_before
    assert _status(outer) == [" M README.md"]


# ── items nested in the moved one are left out (TCW-111 AC 20) ────────────────


def _epic_with_a_part(tmp_path):
    repo = _repository(tmp_path / "project")
    epic = repo / "docs/work/x"
    part = epic / "2026-10-02-part"
    part.mkdir()
    (part / ITEM_STATE).write_text("title: part\nstage: spec\n")
    (part / "tracked.md").write_text("tracked\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "a part")
    return repo, epic, part


def test_a_nested_items_files_are_left_uncommitted(tmp_path):
    repo, epic, part = _epic_with_a_part(tmp_path)
    (part / "new.md").write_text("untracked\n")
    (part / "tracked.md").write_text("changed\n")
    (epic / ITEM_STATE).write_text("title: x\nstage: plan\n")
    sample = epic / "resources" / "sample"
    sample.mkdir(parents=True)
    (sample / ITEM_STATE).write_text("an example file, not an item\n")
    result = _run(repo, epic)
    assert result.returncode == 0, result.stderr
    assert sorted(_last_commit_paths(repo)) == [
        f"docs/work/x/resources/sample/{ITEM_STATE}", f"docs/work/x/{ITEM_STATE}"]
    status = _status(repo)
    assert " M docs/work/x/2026-10-02-part/tracked.md" in status, status
    assert "?? docs/work/x/2026-10-02-part/new.md" in status, status


def _lock(folder: Path) -> None:
    """Make `folder` unlistable. Windows ignores a mode of 0 on a folder,
    so there its owner is denied the right to list it instead."""
    if os.name == "nt":
        subprocess.run(["icacls", str(folder), "/deny", f"{os.getlogin()}:(RD)"],
                       check=True, capture_output=True)
    else:
        folder.chmod(0)


def _unlock(folder: Path) -> None:
    if os.name == "nt":
        subprocess.run(["icacls", str(folder), "/remove:d", os.getlogin()],
                       check=True, capture_output=True)
    else:
        folder.chmod(0o755)


def test_a_folder_the_search_cannot_read_commits_nothing(tmp_path):
    import pytest
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("root reads every folder")
    repo, epic, part = _epic_with_a_part(tmp_path)
    (epic / ITEM_STATE).write_text("title: x\nstage: plan\n")
    locked = epic / "notes"
    locked.mkdir()
    _lock(locked)
    before = _commits(repo)
    try:
        # A Windows administrator's shell reads a folder it is denied, as root
        # does elsewhere. The hook uses this shell, so it is the one to ask.
        readable = subprocess.run(["sh", "-c", 'ls "$1"', "sh", locked.as_posix()],
                                  capture_output=True).returncode == 0
        result = _run(repo, epic)
    finally:
        _unlock(locked)
    if readable:
        pytest.skip("this account's shell reads every folder")
    assert result.returncode != 0
    assert _commits(repo) == before
    assert _git(repo, "diff", "--cached", "--name-only") == ""


def test_the_hook_skips_exactly_the_stage_folders():
    text = SCRIPT.read_text(encoding="utf-8")
    named = set(re.findall(r"-name ([a-z]+)(?![\w.-])", text)) - {"resources", "comments"}
    assert named == {s.name for s in STAGES}


# ── the guide shows the script and a configuration that works ────────────────

GUIDE = REPO / "docs/guide/configuration.md"
HEADING = ("## Example: keeping git in step with each stage change "
           "(something your project adds)")


def _example_section() -> str:
    text = GUIDE.read_text(encoding="utf-8")
    _, found, rest = text.partition("\n" + HEADING + "\n")
    assert found, f"{GUIDE.name} has no heading {HEADING!r}"
    return re.split(r"^## ", rest, maxsplit=1, flags=re.M)[0]


def _first_block(language: str) -> str:
    """The first fenced block of `language` in the example, as its text."""
    m = re.search(rf"^```{language}\n(.*?)^```$", _example_section(), re.M | re.S)
    assert m, f"no ```{language} block under the example heading"
    return m.group(1)


def test_the_guide_shows_the_script_byte_for_byte():
    assert _first_block("sh") == SCRIPT.read_text(encoding="utf-8")


def _example_config(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("TCW_NO_PERSONAL_CONFIG", "1")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True,
                   env=_environment())
    write_config(tmp_path, "id: x\n" + _first_block("yaml"),
                                              encoding="utf-8")
    return load_config(tmp_path)


def test_the_example_configuration_loads_with_no_problems(tmp_path, monkeypatch):
    config = _example_config(tmp_path, monkeypatch)
    assert [str(p) for p in config.problems] == []


def test_every_example_prompt_is_the_pull_text_then_tcws_own(tmp_path, monkeypatch):
    """`- inherit: true` keeps TCW's own instructions after the pull text; a
    writer who drops it fails here."""
    raw = yaml.safe_load(_first_block("yaml"))["work"]["stages"]
    work = _example_config(tmp_path, monkeypatch).work
    prompted = [stage for stage, block in raw.items() if "prompt" in block]
    assert prompted
    for stage in prompted:
        kinds = [b.kind for b in work.stage(stage).prompt]
        assert kinds == ["blob", "builtin"], (stage, kinds)
        assert "git -C" in work.stage(stage).prompt[0].value


def test_the_example_binds_no_pre_hook():
    raw = yaml.safe_load(_first_block("yaml"))["work"]["stages"]
    assert not [stage for stage, block in raw.items() if "pre" in block]
