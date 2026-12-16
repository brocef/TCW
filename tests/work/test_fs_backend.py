"""What only the filesystem backend shows: the files it writes and reads
(TCW-70 Design 3-5; the backend half of AC 2-4 and 6-8)."""

import os
from datetime import date, datetime, timezone

import pytest
import yaml

from tcw.errors import BackendError, MovedWithoutNote, Refused, UsageError
from tcw.work import fs_backend
from tcw.work.backend import Query
from tcw.work.config import parse_work_config
from tcw.work.fs_backend import FsWorkBackend, read_all, work_store_problems
from tcw.work.model import Changes, Slug
from tests.statefiles import write_state, ITEM_STATE
from tests.statefiles import read_state
from tcw.project_files import version_line
from tcw.cli import main
from tests.work.projects import make_project, write_item as project_item

TODAY = date(2026, 10, 2)


class Clock:
    def __init__(self):
        self.at = datetime(2026, 10, 2, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.at


def config(**work):
    work.setdefault("tags", ["bug", "ui", "old"])
    parsed, problems = parse_work_config(work)
    assert problems == []
    return parsed


@pytest.fixture
def work(tmp_path):
    return tmp_path / "work"


@pytest.fixture
def tcw_cli(monkeypatch, capsys):
    """Run `tcw` in-process in a project; (exit code, stdout, stderr)."""
    def run(argv, cwd):
        monkeypatch.chdir(cwd)
        try:
            code = main(argv)
        except SystemExit as stop:
            code = stop.code if isinstance(stop.code, int) else 1
        captured = capsys.readouterr()
        return code, captured.out, captured.err
    return run


def backend_for(work, cfg=None, report=None, clock=None):
    return FsWorkBackend("tcw", work, cfg or config(),
                         report=report if report is not None else (lambda l: None),
                         today=lambda: TODAY, now=clock or Clock())


@pytest.fixture
def backend(work):
    return backend_for(work)


def new(backend, title, request=None, stage="request", **props):
    return backend.create(title, Changes(**props), stage=stage, request=request)


def item_yaml(work, folder):
    return (work / folder / ITEM_STATE).read_text()


def write_item(work, folder, data):
    (work / folder).mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else yaml.safe_dump(data, sort_keys=False)
    write_state(work / folder / ITEM_STATE, text)


# -- AC 2: create ---------------------------------------------------------------

def test_create_writes_exactly_title_stage_priority(backend, work):
    item = new(backend, "Add a widget")
    assert item.slug == Slug("tcw", "2026-10-02-add-a-widget")
    assert item_yaml(work, item.slug.folder) == version_line() + (
        "title: Add a widget\nstage: request\npriority: medium\n")
    assert sorted(p.name for p in (work / item.slug.folder).iterdir()) == [ITEM_STATE]


def test_the_backend_asks_today_when_it_names(work, monkeypatch):
    """Without a `today` of its own, the backend asks the module's `today`
    each time it names a folder, so the suite can give every command one
    day for the whole run (TCW-214)."""
    made = FsWorkBackend("tcw", work, config(), report=lambda l: None, now=Clock())
    monkeypatch.setattr(fs_backend, "today", lambda: date(2031, 1, 2))
    assert new(made, "Late").slug.folder == "2031-01-02-late"


def test_a_second_create_the_same_day_is_refused(backend, work):
    new(backend, "Add a widget")
    with pytest.raises(Refused, match="2026-10-02-add-a-widget"):
        new(backend, "Add a widget")
    assert sorted(p.name for p in work.iterdir()) == ["2026-10-02-add-a-widget"]


def test_a_title_with_no_words_is_untitled(backend):
    assert new(backend, "!!!").slug.folder == "2026-10-02-untitled"


def test_properties_are_written_in_order(backend, work):
    parent = new(backend, "parent")
    item = new(backend, "child", priority="high", effort="low",
               complexity="very-high", add_tags=("ui",), assignee="sam",
               parent=parent.slug.folder, add_blocked_by=("other.work/x",))
    assert item_yaml(work, item.slug.folder) == version_line() + (
        "title: child\nstage: request\npriority: high\neffort: low\n"
        "complexity: very-high\ntags:\n- ui\nassignee: sam\n"
        f"parent: tcw.work/{parent.slug.folder}\nblocked-by:\n- other.work/x\n")


def test_create_validates_its_properties(backend, work):
    with pytest.raises(UsageError):
        new(backend, "x", add_tags=("nosuch",))
    assert not work.exists() or list(work.iterdir()) == []


# -- AC 3: the request -------------------------------------------------------------

def test_the_request_is_written_verbatim(backend, work):
    item = new(backend, "X", request="line one\n")
    path = work / item.slug.folder / "request" / "request.md"
    assert path.read_text() == "line one\n"
    assert backend.read_request(item.slug.folder) == "line one\n"


def test_an_inbox_item_keeps_its_text_in_the_same_place(backend, work):
    item = new(backend, "Y", request="line one\n", stage="inbox")
    assert "stage: inbox\n" in item_yaml(work, item.slug.folder)
    assert (work / item.slug.folder / "request" / "request.md").read_text() == "line one\n"
    assert not list(work.rglob("intake.md"))


def test_an_empty_request_writes_nothing(backend, work):
    item = new(backend, "Z", request="")
    assert not (work / item.slug.folder / "request").exists()
    assert backend.read_request(item.slug.folder) is None


def test_a_failed_create_removes_its_folder(backend, work, monkeypatch):
    real = fs_backend._replace_file

    def fail_on_the_request(path, text):
        if path.name == "request.md":
            raise OSError("disk full")
        real(path, text)

    monkeypatch.setattr(fs_backend, "_replace_file", fail_on_the_request)
    with pytest.raises(OSError):
        new(backend, "X", request="text")
    assert list(work.iterdir()) == []


# -- AC 4: reading -----------------------------------------------------------------

@pytest.mark.parametrize("text, key", [
    ("title: t\nstage: request\ncreated: 2026-01-01\n", "created"),
    ("stage: request\n", "title"),
    ("title: t\nstage: request\npriority: 3\n", "priority"),
    ("title: t\nstage: [request\n", None),
    ("- a list\n", None),
    ("title: t\nstage: request\ntags: ui\n", "tags"),
    ("title: t\nstage: request\nparent: a/b/c\n", "parent"),
    ("title: t\nstage: request\neffort: huge\n", "effort"),
])
def test_strict_reading(backend, work, text, key):
    write_item(work, "2026-10-01-x", text)
    with pytest.raises(BackendError) as error:
        backend.read("2026-10-01-x")
    assert ITEM_STATE in str(error.value)
    if key:
        assert key in str(error.value)


@pytest.mark.parametrize("stage", ["verify", "postmortem", "plan"])
def test_a_stage_that_is_not_enabled_reads_as_no_stage(work, stage):
    backend = backend_for(work, config(stages={"plan": {"enabled": False}}))
    write_item(work, "2026-10-01-x", {"title": "t", "stage": stage})
    assert backend.read("2026-10-01-x").stage is None


def test_an_absent_priority_reads_as_medium(backend, work):
    write_item(work, "2026-10-01-x", {"title": "t", "stage": "spec"})
    assert backend.read("2026-10-01-x").priority == "medium"


def test_a_stored_reference_is_a_full_identifier(backend, work):
    write_item(work, "2026-10-01-x", {"title": "t", "stage": "spec",
                                      "parent": "tcw.work/2026-10-01-p",
                                      "blocked-by": ["tcw.work/2026-10-01-q", "o.work/r"]})
    item = backend.read("2026-10-01-x")
    assert item.parent == Slug("tcw", "2026-10-01-p")
    assert item.blocked_by == (Slug("tcw", "2026-10-01-q"), Slug("o", "r"))


@pytest.mark.parametrize("key, value", [
    ("parent", "2026-10-01-p"), ("parent", "tcw/2026-10-01-p"),
    ("blocked-by", ["2026-10-01-q"]), ("blocked-by", ["o/r"])])
def test_a_3x_reference_makes_the_item_unreadable_naming_tcw_migrate(backend, work,
                                                                    key, value):
    """A bare folder or `<project>/<folder>` was a 3.x reference (TCW-110
    Design 5.2): reported where it is read, never read as this project's."""
    write_item(work, "2026-10-01-x", {"title": "t", "stage": "spec", key: value})
    with pytest.raises(BackendError) as caught:
        backend.read("2026-10-01-x")
    assert f"({key})" in str(caught.value) and "tcw migrate" in str(caught.value)


def test_an_edit_keeps_a_stage_that_reads_as_none(backend, work):
    write_item(work, "2026-10-01-x", {"title": "t", "stage": "verify"})
    backend.update("2026-10-01-x", Changes(priority="high"))
    data = yaml.safe_load(item_yaml(work, "2026-10-01-x"))
    assert data["stage"] == "verify" and data["priority"] == "high"


def test_a_tag_removed_from_the_registry_is_kept_and_can_be_removed(work):
    write_item(work, "2026-10-01-x", {"title": "t", "stage": "spec",
                                      "tags": ["gone"]})
    backend = backend_for(work)
    assert backend.read("2026-10-01-x").tags == ("gone",)
    assert backend.update("2026-10-01-x", Changes(priority="high")).tags == ("gone",)
    assert backend.update("2026-10-01-x", Changes(remove_tags=("gone",))).tags == ()
    with pytest.raises(UsageError):
        backend.update("2026-10-01-x", Changes(add_tags=("nosuch",)))


# -- listing -------------------------------------------------------------------------

def test_list_skips_what_is_not_an_item(backend, work):
    item = new(backend, "x")
    (work / "notes").mkdir()
    (work / "README.md").write_text("hi")
    (work / "2026-13-01-bad-date").mkdir()
    (work / "2026-10-01-no-item-yaml").mkdir()
    assert [i.slug for i in backend.list(Query())] == [item.slug]


def test_one_unreadable_item_fails_list_and_read_all_returns_the_rest(backend, work):
    good = new(backend, "good")
    write_item(work, "2026-10-01-bad", "title: [x\n")
    with pytest.raises(BackendError, match="2026-10-01-bad"):
        backend.list(Query())
    items, bad = read_all(work, "tcw", backend.enabled)
    assert [i.slug for i in items] == [good.slug]
    assert [b.path.parent.name for b in bad] == ["2026-10-01-bad"]


def test_list_is_in_folder_name_order(backend, work):
    write_item(work, "2026-09-01-b", {"title": "b", "stage": "spec"})
    write_item(work, "2026-09-01-a", {"title": "a", "stage": "spec"})
    write_item(work, "2026-08-01-z", {"title": "z", "stage": "spec"})
    assert [i.slug.folder for i in backend.list(Query())] == [
        "2026-08-01-z", "2026-09-01-a", "2026-09-01-b"]


# -- atomic writes ---------------------------------------------------------------------

def test_a_failed_replace_leaves_the_old_file(backend, work, monkeypatch):
    item = new(backend, "x")
    before = item_yaml(work, item.slug.folder)

    def boom(src, dst):
        raise OSError("interrupted")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        backend.update(item.slug.folder, Changes(priority="high"))
    assert item_yaml(work, item.slug.folder) == before
    assert sorted(p.name for p in (work / item.slug.folder).iterdir()) == [ITEM_STATE]


# -- AC 6: comments ----------------------------------------------------------------------

def test_a_comment_is_a_timestamped_file(backend, work):
    folder = new(backend, "x").slug.folder
    backend.comment(folder, "hi\n")
    [path] = (work / folder / "comments").iterdir()
    assert path.name == "20261002T120000Z.md" and path.read_text() == "hi\n"


def test_two_comments_in_one_second_do_not_overwrite(backend, work):
    folder = new(backend, "x").slug.folder
    backend.comment(folder, "first")
    backend.comment(folder, "second")
    files = sorted((work / folder / "comments").iterdir())
    assert [p.name for p in files] == ["20261002T120000Z.md", "20261002T120001Z.md"]
    assert files[0].read_text() == "first"


def test_an_empty_comment_is_a_usage_error(backend):
    with pytest.raises(UsageError):
        backend.comment(new(backend, "x").slug.folder, "  \n")


def test_read_comments(work):
    clock = Clock()
    backend = backend_for(work, clock=clock)
    folder = new(backend, "x").slug.folder
    for second, text in enumerate(("one", "two", "three")):
        clock.at = clock.at.replace(second=second)
        backend.comment(folder, text)
    (work / folder / "comments" / "notes.txt").write_text("not a comment")
    newest = backend.read_comments(folder, 2)
    assert [(c.text, c.at.second, c.author) for c in newest] == [
        ("three", 2, None), ("two", 1, None)]


def test_a_comment_that_is_not_utf8_is_an_error(backend, work):
    folder = new(backend, "x").slug.folder
    (work / folder / "comments").mkdir()
    (work / folder / "comments" / "20261002T120000Z.md").write_bytes(b"\xff\xfe")
    with pytest.raises(BackendError, match="20261002T120000Z"):
        backend.read_comments(folder)


# -- AC 7: the trace -----------------------------------------------------------------------

def test_a_note_that_cannot_be_written_leaves_the_move(backend, work):
    folder = new(backend, "x").slug.folder
    (work / folder / "comments").write_text("in the way")
    with pytest.raises(MovedWithoutNote):
        backend.set_stage(folder, "plan", "skip")
    assert yaml.safe_load(item_yaml(work, folder))["stage"] == "plan"


# -- AC 8: rename ---------------------------------------------------------------------------

def test_rename_rewrites_references_and_reports_mentions(work):
    # The backend's `move` writes the reference fields it owns and its own
    # `id`, calls `before_folder`, and moves the folder last (TCW-114 Design
    # 7.2). It no longer lists mentions: `tcw work rename` does, tested below.
    lines = []
    backend = backend_for(work, report=lines.append)
    a = new(backend, "A")
    write_item(work, "2026-10-01-b", {"title": "b", "stage": "verify",
                                      "parent": str(a.slug)})
    write_item(work, "2026-10-01-c", {"title": "c", "stage": "spec",
                                      "blocked-by": [str(a.slug)]})
    seen = []
    pairs = backend.move(a.slug.folder, "2026-10-02-new-words",
                         lambda: seen.append((work / a.slug.folder).is_dir()))
    assert seen == [True]                 # the folder had not moved yet
    assert pairs == [(a.slug, Slug("tcw", "2026-10-02-new-words"))]
    assert backend.read("2026-10-02-new-words").title == "A"
    b = read_state(work / "2026-10-01-b" / ITEM_STATE)
    c = read_state(work / "2026-10-01-c" / ITEM_STATE)
    # The reference is rewritten in the text; nothing else is added.
    assert b == {"title": "b", "stage": "verify",
                 "parent": "tcw.work/2026-10-02-new-words"}
    assert c["blocked-by"] == ["tcw.work/2026-10-02-new-words"]
    assert any(line.startswith("moved ") for line in lines)
    assert not any("not rewritten" in line for line in lines)
    assert not list(work.rglob("renames.yaml"))


def test_a_rename_prints_each_mention_once(tcw_cli, tmp_path):
    # Mentions are listed by `tcw work rename` after the move, one line per
    # line of text that still names the old identifier (TCW-114 Design 5.8).
    root = make_project(tmp_path, "p")
    a = project_item(root, "2026-10-01-a", {"title": "a", "stage": "spec"})
    (a / "spec").mkdir()
    (a / "spec" / "spec.md").write_text("intro\nsee 2026-10-01-a\nand 2026-10-01-a\n")
    code, out, err = tcw_cli(["work", "rename", "2026-10-01-a", "new-words"], root)
    assert (code, out) == (0, "p.work/2026-10-01-a -> p.work/2026-10-01-new-words\n")
    spec = root / "docs" / "work" / "2026-10-01-new-words" / "spec" / "spec.md"
    for number in (2, 3):
        mention = f"{spec.as_posix()}:{number}: names p.work/2026-10-01-a, not rewritten"
        assert err.splitlines().count(mention) == 1, err


def test_rename_takes_a_full_name_with_the_same_date(tcw_cli, tmp_path):
    root = make_project(tmp_path, "p")
    project_item(root, "2026-10-02-a", {"title": "a", "stage": "spec"})
    code, out, _ = tcw_cli(["work", "rename", "2026-10-02-a", "2026-10-02-b"], root)
    assert (code, out) == (0, "p.work/2026-10-02-a -> p.work/2026-10-02-b\n")


@pytest.mark.parametrize("name", ["New Words", "2026-01-01-other", "a_b"])
def test_rename_refuses_a_name_that_is_not_folder_shaped(tcw_cli, tmp_path, name):
    root = make_project(tmp_path, "p")
    project_item(root, "2026-10-02-a", {"title": "a", "stage": "spec"})
    code, out, err = tcw_cli(["work", "rename", "2026-10-02-a", name], root)
    assert (code, out) == (2, "")
    assert (root / "docs" / "work" / "2026-10-02-a").is_dir()


def test_move_refuses_a_new_last_part_with_another_date(backend, work):
    a = new(backend, "A")
    with pytest.raises(UsageError, match="keeps the date 2026-10-02"):
        backend.move(a.slug.folder, "2026-01-01-other", lambda: None)
    assert (work / a.slug.folder).is_dir()


def test_rename_to_an_existing_name_is_refused(tcw_cli, tmp_path):
    root = make_project(tmp_path, "p")
    project_item(root, "2026-10-02-a", {"title": "a", "stage": "spec"})
    project_item(root, "2026-10-02-b", {"title": "b", "stage": "spec"})
    code, out, err = tcw_cli(["work", "rename", "2026-10-02-a", "b"], root)
    assert (code, out) == (3, "") and "already exists" in err
    assert (root / "docs" / "work" / "2026-10-02-a").is_dir()


def test_rename_refuses_with_an_unreadable_item_and_moves_nothing(backend, work):
    a = new(backend, "A")
    write_item(work, "2026-10-01-bad", "title: [x\n")
    called = []
    with pytest.raises(BackendError, match="2026-10-01-bad"):
        backend.move(a.slug.folder, "2026-10-02-new-words", lambda: called.append(1))
    assert called == []
    assert (work / a.slug.folder).is_dir()


# -- the validate checks ----------------------------------------------------------------------

def test_work_store_problems(work):
    cfg = config()
    backend = backend_for(work, cfg)
    new(backend, "fine", add_tags=("ui",))
    write_item(work, "2026-10-01-bad", "title: t\nstage: request\ncreated: x\n")
    write_item(work, "2026-10-01-lost", {"title": "t", "stage": "verify"})
    write_item(work, "2026-10-01-tagged", {"title": "t", "stage": "spec",
                                           "tags": ["gone"]})
    (work / "inbox").mkdir()
    (work / "dod.yaml").write_text("- tests pass\n")
    (work / ".gitkeep").write_text("")

    found = {(f.severity, os.path.basename(os.path.dirname(f.where))
              if f.where.endswith(ITEM_STATE) else os.path.basename(f.where)):
             f.message for f in work_store_problems(work, "tcw", cfg)}
    assert set(found) == {("error", "2026-10-01-bad"), ("error", "2026-10-01-lost"),
                          ("warning", "2026-10-01-tagged"), ("error", "inbox"),
                          ("warning", "dod.yaml")}
    assert "created" in found[("error", "2026-10-01-bad")]
    assert "'verify'" in found[("error", "2026-10-01-lost")]
    # Since TCW-111 the store's shape is Design 2.6's: a stage name is
    # reserved in the work store (row c), and a file in its root is part of
    # no object (row d). The reserved name points a 2.x store to its guide.
    assert found[("error", "inbox")] == ("'inbox' is reserved in the work store; see "
                                         "docs/upgrading/migration-guide-2.8-to-3.0.0.md for the "
                                         "work store layout")
    assert found[("warning", "dod.yaml")] == "is not part of any object"
    assert "gone" in found[("warning", "2026-10-01-tagged")]


def test_every_file_written_is_reported(work):
    lines = []
    backend = backend_for(work, report=lines.append)
    item = new(backend, "x", request="text")
    backend.comment(item.slug.folder, "hi")
    assert any(ITEM_STATE in l for l in lines)
    assert any("request.md" in l for l in lines)
    assert any("comments" in l for l in lines)
