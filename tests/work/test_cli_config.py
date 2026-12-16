"""Configuration through the `tcw work` commands (TCW-70 AC 20, AC 21, and
`lifecycle` listing the enabled stages with their bindings)."""

import io
import json
import shlex
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest

from tcw.cli import main
from tcw.work.resolve import BODY_CAP, packaged_text
from tests.work.removed_2x import REMOVED_2X_COMMANDS
from tests.work.projects import make_project

TODAY = date.today().isoformat()
GUIDE = "docs/upgrading/migration-guide-2.8-to-3.0.0.md"


@dataclass
class Result:
    code: int
    out: str
    err: str


@pytest.fixture
def tcw(monkeypatch, capsys):
    def run(argv, cwd, stdin=""):
        monkeypatch.chdir(cwd)
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
        try:
            code = main(["work", *argv])
        except SystemExit as stop:
            code = stop.code if isinstance(stop.code, int) else 1
        captured = capsys.readouterr()
        return Result(code, captured.out, captured.err)
    return run


def packaged_lines(name, slug=None):
    """TCW's own lines for a stage on a filesystem project, as `stage prompt`
    prints them for an item: backend passages filtered and `<slug>` filled in
    (TCW-74 Design 3 and 4.2)."""
    from tcw.work.passages import filter_backend
    text = filter_backend(packaged_text("prompts", name), "filesystem")
    slug = f"p.work/{TODAY}-x" if slug is None else slug
    return [line.replace("<slug>", slug) for line in text.splitlines()
            if line.strip() and "{{" not in line]


def spec_prompt(tmp_path, prompt=None):
    config = {} if prompt is None else {"stages": {"spec": {"prompt": prompt}}}
    root = make_project(tmp_path, "p", config=config)
    (root / "house.md").write_text("HOUSE RULES\n")
    return root


# -- AC 20 -------------------------------------------------------------------------------

def test_a_removed_key_refuses_every_command(tcw, tmp_path):
    root = make_project(tmp_path, "p", config={"tracker": {"provider": "jira"}})
    r = tcw(["list"], root)
    assert r.code == 1
    assert "work.tracker" in r.err and GUIDE in r.err
    assert "docs/migration-guide-2.8-to-3.0.0.md" not in r.err


# -- AC 21: which bindings compose --------------------------------------------------------

def test_inherit_then_a_file(tcw, tmp_path):
    # `inherit: true` in place of 2.x's `builtin: true` (TCW-72 AC 20).
    root = spec_prompt(tmp_path, [{"inherit": True}, {"file": "house.md"}])
    tcw(["new", "X"], root)
    r = tcw(["stage", "prompt", "spec", f"{TODAY}-x"], root)
    assert r.code == 0, r.err
    assert all(line in r.out for line in packaged_lines("spec"))
    assert r.out.index(packaged_lines("spec")[-1]) < r.out.index("HOUSE RULES")


def test_a_list_without_builtin_replaces_the_packaged_text(tcw, tmp_path):
    root = spec_prompt(tmp_path, [{"file": "house.md"}])
    r = tcw(["stage", "prompt", "spec"], root)
    assert "HOUSE RULES" in r.out
    assert not any(line in r.out for line in packaged_lines("spec"))


def test_an_empty_list_composes_to_nothing(tcw, tmp_path):
    root = spec_prompt(tmp_path, [])
    r = tcw(["stage", "prompt", "spec"], root)
    assert r.code == 0
    assert "HOUSE RULES" not in r.out
    assert not any(line in r.out for line in packaged_lines("spec"))


def test_no_prompt_key_is_the_packaged_text(tcw, tmp_path):
    root = spec_prompt(tmp_path)
    r = tcw(["stage", "prompt", "spec"], root)
    assert all(line in r.out for line in packaged_lines("spec", "<slug>"))


# -- AC 21: the request span ---------------------------------------------------------------

def test_the_request_fills_the_span(tcw, tmp_path):
    root = spec_prompt(tmp_path)
    tcw(["new", "X"], root, stdin="line one\n")
    r = tcw(["stage", "prompt", "spec", f"{TODAY}-x"], root)
    assert "line one" in r.out
    assert "{{tcw:request}}" not in r.out and "{{tcw:body}}" not in r.out


def test_no_request_shows_the_span_text(tcw, tmp_path):
    root = spec_prompt(tmp_path)
    tcw(["new", "X"], root)
    r = tcw(["stage", "prompt", "spec", f"{TODAY}-x"], root)
    assert "The request, read as filed:\n\n`tcw work show " in r.out
    assert "` prints it.\n" in r.out
    assert "{{tcw:request}}" not in r.out


def test_a_stage_whose_text_is_missing_fails(tcw, tmp_path, monkeypatch):
    import tcw.work.resolve as resolve

    def broken():
        raise resolve.ResolveError("built-in prompt for stage 'review' is missing "
                                   "from the installed package "
                                   "(tcw/work/prompts/review.md)")
    monkeypatch.setattr(resolve, "load_builtins", broken)
    root = spec_prompt(tmp_path)
    r = tcw(["stage", "prompt", "review"], root)
    assert r.code == 1
    assert "tcw/work/prompts/review.md" in r.err


def test_the_output_names_no_removed_command(tcw, tmp_path):
    root = spec_prompt(tmp_path)
    tcw(["new", "X"], root)
    r = tcw(["stage", "prompt", "spec", f"{TODAY}-x"], root)
    assert r.code == 0
    named = [c for c in REMOVED_2X_COMMANDS if c in r.out]
    assert named == []


# -- AC 21: what a generate binding receives --------------------------------------------

GENERATOR = """\
import json, os, sys
from pathlib import Path
Path("seen.json").write_text(json.dumps({
    "stdin": sys.stdin.read(), "cwd": os.getcwd(),
    "slug": os.environ.get("TCW_SLUG"),
    "role": os.environ.get("TCW_HOOK_ROLE")}))
print("GENERATED")
"""


@pytest.fixture
def generated(tcw, tmp_path):
    root = spec_prompt(tmp_path, [{"generate": f"{shlex.quote(Path(sys.executable).as_posix())} gen.py"}])
    (root / "gen.py").write_text(GENERATOR)

    def run(request):
        tcw(["new", "X"], root, stdin=request)
        r = tcw(["stage", "prompt", "spec", f"{TODAY}-x"], root)
        assert r.code == 0, r.err
        assert "GENERATED" in r.out
        seen = json.loads((root / "seen.json").read_text())
        return root, seen, json.loads(seen["stdin"])
    return run


def test_a_generate_binding_gets_one_record(generated):
    root, seen, payload = generated("line one\n")
    assert set(payload) == {"schema", "item", "request", "hook"}
    assert payload["schema"] == 2
    assert payload["item"]["full-id"] == f"p.work/{TODAY}-x"
    assert payload["request"] == "line one\n"
    assert set(payload["hook"]) == {"role", "kind", "id", "phase",
                                    "body_truncated", "axis"}
    assert payload["hook"]["body_truncated"] is False
    assert seen["cwd"] == str(root.resolve())
    assert seen["slug"] == f"p.work/{TODAY}-x"
    assert seen["role"]


def test_no_request_is_null(generated):
    _, _, payload = generated("")
    assert payload["request"] is None


def test_a_long_request_arrives_cut(generated):
    _, _, payload = generated("x" * (BODY_CAP + 10))
    assert payload["hook"]["body_truncated"] is True
    assert len(payload["request"].encode()) <= BODY_CAP


# -- lifecycle -------------------------------------------------------------------------

def test_lifecycle_lists_the_enabled_stages_with_their_bindings(tcw, tmp_path):
    root = make_project(tmp_path, "p", config={"stages": {
        "plan": {"enabled": False},
        "spec": {"pre": [{"command": "true"}], "post": [{"skill": "tidy"}]}}})
    r = tcw(["lifecycle", "--json"], root)
    assert r.code == 0, r.err
    stages = {s["name"]: s for s in json.loads(r.out)["stages"]}
    assert not stages["plan"]["enabled"]
    assert stages["spec"]["enabled"] and stages["request"]["enabled"]
    assert stages["spec"]["bindings"]["pre"] == [{"command": "true"}]
    assert stages["spec"]["bindings"]["post"] == [{"skill": "tidy"}]
    assert stages["spec"]["bindings"]["prompt"] == [{"builtin": True}]
    r = tcw(["lifecycle", "--stage", "spec"], root)
    assert "skill:tidy" in r.out and "command:true" in r.out
