"""A link marked as known to be missing, and `tcw validate --allow
dangling-links` (TCW-14)."""

from __future__ import annotations

import os
import sys
import time

import pytest

from tcw.validate import KNOWN_MISSING, known_missing_marks, links_outside_code
from tests.objectcli import findings, obj, project, store, tcw  # noqa: F401  (a fixture)
from tests.recordlayout import layout_project, running_ahead, write_record  # noqa: F401  (fixture)

GONE = "[gone](tcw://demo.taxonomy/never-was)"
MARKED = GONE + KNOWN_MISSING
ALLOW = ["validate", "--allow", "dangling-links"]
TERM = "docs/taxonomy/till/description.md"


def described(tmp_path, text: str):
    """A project whose one term, `till`, is described by `text`."""
    root = project(tmp_path, work={})
    (obj(root, "taxonomy", "till", name="Till") / "description.md").write_text(
        text, encoding="utf-8")
    return root


def line_of(ran, check: str) -> str:
    """The closing line of `check`, without its name."""
    found = [line for line in ran.err.splitlines() if line.startswith(f"{check}: ")]
    assert len(found) == 1, ran
    return found[0].split(": ", 1)[1]


def test_a_marked_link_to_nothing_passes(tcw, tmp_path):  # noqa: F811
    ran = tcw(["validate"], described(tmp_path, f"See {MARKED}.\n"))
    assert (ran.code, ran.out) == (0, ""), ran
    assert line_of(ran, "links") == "pass; 1 known to be missing"
    assert ran.err.splitlines()[-1] == "0 errors, 0 warnings, 0 unresolved"


def test_another_link_to_nothing_is_still_an_error(tcw, tmp_path):  # noqa: F811
    root = described(tmp_path, f"{MARKED} and [new](tcw://demo.taxonomy/nor-this).\n")
    plain, allowed = tcw(["validate"], root), tcw(ALLOW, root)
    assert (plain.code, allowed.code) == (1, 0), (plain, allowed)
    assert plain.out == allowed.out and len(findings(plain)) == 1, (plain, allowed)
    assert "nor-this" in plain.out and "never-was" not in plain.out, plain
    assert line_of(plain, "links") == "fail (1 error); 1 known to be missing"
    assert line_of(allowed, "links") == "fail (1 error), allowed; 1 known to be missing"


def test_a_broken_record_fails_with_the_option_too(tcw, tmp_path):  # noqa: F811
    root = described(tmp_path, f"{GONE}\n")
    state = store(root, "taxonomy") / "till" / "tcw-taxonomy.yaml"
    state.write_text(state.read_text() + "name: Again\n")
    ran = tcw(ALLOW, root)
    assert ran.code == 1, ran
    assert line_of(ran, "links") == "fail (1 error), allowed", ran


@pytest.mark.parametrize("address, severity", [
    ("tcw://demo.nonsense/x", "error"),                   # malformed
    ("tcw://C/demo/cli/x", "error"),                      # the form of TCW 3
    ("tcw://nobody.taxonomy/till", "error"),              # a project nobody declares
    ("tcw://shop.taxonomy/till", "unresolved"),           # declared, and not here
])
@pytest.mark.parametrize("argv", [["validate"], ALLOW], ids=["plain", "allowed"])
def test_a_mark_hides_only_what_does_not_exist(tcw, tmp_path, address, severity, argv):  # noqa: F811
    from tests.projectfiles import config_file
    root = described(tmp_path, f"[x]({address}){KNOWN_MISSING}\n")
    config = config_file(root)
    config.write_text(config.read_text() + "children: [shop]\n")
    ran = tcw(argv, root)
    assert [line for line in findings(ran)
            if line.startswith(f"{severity}: {TERM}: ") and address in line], ran
    assert "known to be missing" not in ran.err, ran
    assert ran.code == (1 if severity == "error" else 0), ran


@pytest.mark.skipif(sys.platform == "win32" or not hasattr(os, "geteuid") or os.geteuid() == 0,
                    reason="needs a folder its owner may not read")
@pytest.mark.parametrize("namespace, closed", [
    ("capabilities", "."), ("capabilities", "cli"), ("capabilities", "cli/x"), ("work", ".")])
def test_a_mark_does_not_hide_a_folder_that_cannot_be_read(tcw, tmp_path, namespace, closed):  # noqa: F811
    """Whether the object is there is not known."""
    path = "cli/x" if namespace == "capabilities" else "2026-01-01-x"
    root = described(tmp_path, f"[x](tcw://demo.{namespace}/{path}){KNOWN_MISSING}\n")
    (store(root, namespace) / path).mkdir(parents=True)
    folder = store(root, namespace) / closed
    folder.chmod(0)
    try:
        ran = tcw(ALLOW, root)
    finally:
        folder.chmod(0o755)
    assert ran.code == 1 and "known to be missing" not in ran.err, ran
    assert [line for line in findings(ran) if line.startswith(f"error: {TERM}: ")], ran
    assert "allowed" not in line_of(ran, "links"), ran


@pytest.mark.parametrize("text, said", [
    (f"[here](tcw://demo.taxonomy/till){KNOWN_MISSING}", "it exists"),
    (f"No link. {KNOWN_MISSING}", "follows no link"),
    ("[x](tcw://demo.taxonomy/till \"a title\")" + KNOWN_MISSING, "it exists"),
    (f"[x][till]{KNOWN_MISSING}\n\n[till]: tcw://demo.taxonomy/till", "follows no link"),
    (f"[till]: tcw://demo.taxonomy/till\n{KNOWN_MISSING}", "follows no link"),
    (f"{MARKED}{KNOWN_MISSING}", "follows no link"),
    (f"{GONE} text {KNOWN_MISSING}", "follows no link"),
    (f"{GONE}\n{KNOWN_MISSING}", "follows no link"),
    (f"[a folder](tcw://demo.path/no/such){KNOWN_MISSING}", "only an object's address can be"),
    ("<!-- tcw: know-missing -->", "is no mark TCW knows"),
    ("<!-- TCW: Known-Missing -->", "is no mark TCW knows"),
])
def test_a_mark_that_is_wrong_is_a_warning_with_its_line(tcw, tmp_path, text, said):  # noqa: F811
    ran = tcw(["validate"], described(tmp_path, f"First line.\n\n{text}\n"))
    warned = [line for line in findings(ran) if line.startswith("warning: ")]
    line = 3 + text[:text.lower().index("<!-- ")].count("\n")
    assert len(warned) == 1 and warned[0].startswith(f"warning: {TERM}:{line}: "), ran
    assert said in warned[0], ran


@pytest.mark.parametrize("text", [
    f"`{MARKED}`", f"```\n{MARKED}\n```", f"Write `{KNOWN_MISSING}` after it.",
    "<!-- tcw-example: unary/bookshelf -->", "<!-- about tcw: a note -->"])
def test_code_and_other_comments_are_left_alone(tcw, tmp_path, text):  # noqa: F811
    ran = tcw(["validate"], described(tmp_path, text + "\n"))
    assert (ran.code, ran.out) == (0, "") and "known to be missing" not in ran.err, ran


@pytest.mark.parametrize("text", [
    f"| a | b |\n| --- | --- |\n| {MARKED} | x |", f"- {MARKED}\n- two",
    f"{GONE} \t{KNOWN_MISSING}", f"{GONE}<!--tcw:known-missing-->",
    "[gone](TCW://demo.taxonomy/never-was)" + KNOWN_MISSING,
    f'[gone](tcw://demo.taxonomy/never-was "a (good) title"){KNOWN_MISSING}',
    f"[gone](<tcw://demo.taxonomy/never-was>){KNOWN_MISSING}",
    f"[gone]( tcw://demo.taxonomy/never-was ) {KNOWN_MISSING}",
    f"<tcw://demo.taxonomy/never-was>{KNOWN_MISSING}"])
def test_a_mark_counts_wherever_a_link_stands(tcw, tmp_path, text):  # noqa: F811
    ran = tcw(["validate"], described(tmp_path, text + "\n"))
    assert (ran.code, ran.out) == (0, ""), ran
    assert line_of(ran, "links") == "pass; 1 known to be missing"


def test_a_mark_counts_in_a_resource(tcw, tmp_path):  # noqa: F811
    root = described(tmp_path, "")
    resources = store(root, "taxonomy") / "till" / "resources"
    resources.mkdir()
    (resources / "old.md").write_text(MARKED)
    ran = tcw(["validate"], root)
    assert (ran.code, ran.out) == (0, "") and line_of(ran, "links").endswith("1 known to be missing")


def test_marks_in_a_front_matter_record(tcw, tmp_path, running_ahead):  # noqa: F811
    app = layout_project(tmp_path, "app", layout="front-matter")
    gone = f"[x](tcw://app.taxonomy/never-was){KNOWN_MISSING}"
    write_record(app, "taxonomy", "till", layout="front-matter",
                 description=f"{gone}\n{KNOWN_MISSING}\n", name="Till", kind="Vocabulary")
    file = store(app, "taxonomy") / "till" / "description.md"
    ran = tcw(["validate"], app)
    line = file.read_text().splitlines().index(KNOWN_MISSING) + 1
    assert ran.code == 0 and line_of(ran, "links") == "pass (1 warning); 1 known to be missing", ran
    assert findings(ran)[0].startswith(f"warning: {TERM}:{line}: "), ran


def test_a_rename_rewrites_a_marked_link_and_keeps_the_mark(tcw, tmp_path):  # noqa: F811
    root = described(tmp_path, f"[desk](tcw://demo.taxonomy/desk){KNOWN_MISSING}\n")
    obj(root, "taxonomy", "desk", name="Desk")
    done = tcw(["taxonomy", "rename", "desk", "table"], root)
    assert done.code == 0, done
    assert (root / TERM).read_text() == f"[desk](tcw://demo.taxonomy/table){KNOWN_MISSING}\n"


def test_the_option_takes_one_value(tcw, tmp_path):  # noqa: F811
    ran = tcw(["validate", "--allow", "links"], project(tmp_path, work={}))
    assert ran.code == 2 and "dangling-links" in ran.err, ran


def test_comments_that_are_never_closed_are_read_in_one_pass():
    began = time.process_time()
    assert known_missing_marks("<!-- tcw: " * 100_000 + KNOWN_MISSING)[0] == set()
    assert time.process_time() - began < 5


def test_the_marks_are_found_by_place():
    text = f"{GONE} then {MARKED}"
    ends = [link.end for link in links_outside_code(text)]
    assert known_missing_marks(text) == ({ends[1]}, [])
