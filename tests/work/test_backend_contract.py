"""What every work backend does, run against each one (TCW-70 AC 1, TCW-71
AC 25): the in-memory backend, the filesystem backend, and the Jira backend
over the fake.

A case that depends on how a backend names folders takes the name from what
`create` returned. A case resting on a fact a backend declares differently
skips by reading that fact, never by naming the backend (TCW-71 Design 15.3a);
no case here needs to today.
"""

from datetime import date, datetime, timezone

import pytest
import yaml

from tcw.errors import NotFound, UsageError
from tcw.work.backend import Query, WorkBackend
from tcw.work.config import parse_work_config
from tcw.work.fs_backend import FsWorkBackend
from tcw.work.jira.backend import JiraBackend
from tcw.work.jira.config import parse_jira_config
from tcw.work.model import Changes
from tests.work.jira.conftest import EMAIL_ENV, STATUSES, TOKEN_ENV, jira_config
from tests.work.jira.fake import FakeJira
from tests.work.memory_backend import MemoryBackend
from tests.statefiles import write_state, ITEM_STATE

TAGS = ["bug", "docs", "ui", "api"]

#: `make()` with no user: each backend's ordinary setup.
DEFAULT = object()


class _Clock:
    def __init__(self):
        self.at = datetime(2026, 10, 2, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.at


def _memory(tmp_path, monkeypatch, user):
    backend = MemoryBackend(tmp_path / "work", user=None if user is DEFAULT else user)
    return backend, backend.set_reported_stage


def _filesystem(tmp_path, monkeypatch, user):
    user = None if user is DEFAULT else user
    config, problems = parse_work_config({"tags": TAGS})
    assert problems == []
    backend = FsWorkBackend("tcw", tmp_path / "work", config, user,
                            report=lambda line: None,
                            today=lambda: date(2026, 10, 2), now=_Clock())

    def put_stage(folder, stage):
        path = tmp_path / "work" / folder / ITEM_STATE
        data = yaml.safe_load(path.read_text())
        data["stage"] = "verify" if stage is None else stage
        write_state(path, yaml.safe_dump(data, sort_keys=False))

    return backend, put_stage


def _jira(tmp_path, monkeypatch, user):
    """The fake's account is `user`; with `user=None` the credential
    variables are unset, which is how Jira mode has no user (R3)."""
    fake = FakeJira().install(monkeypatch)
    if user is None:
        monkeypatch.delenv(EMAIL_ENV, raising=False)
        monkeypatch.delenv(TOKEN_ENV, raising=False)
    else:
        monkeypatch.setenv(EMAIL_ENV, "dev@example.test")
        monkeypatch.setenv(TOKEN_ENV, "token")
        fake.account("dev@example.test", "acct-dev" if user is DEFAULT else user, "Dev")
    config, problems = parse_work_config(jira_config(tags=TAGS))
    assert problems == []
    jira, problems = parse_jira_config(config.jira)
    assert problems == []
    backend = JiraBackend("tcw", tmp_path / "work", config, jira,
                          report=lambda line: None)
    fake.projects["TCW"].statuses += ("Backlog",)

    def put_stage(folder, stage):
        key = folder.split("-", 2)
        ticket = fake.tickets[f"{key[0]}-{key[1]}"]
        ticket.status = "Backlog" if stage is None else STATUSES[stage]

    return backend, put_stage


@pytest.fixture(params=[_memory, _filesystem, _jira], ids=["memory", "filesystem", "jira"])
def make(request, tmp_path, monkeypatch):
    return lambda user=DEFAULT: request.param(tmp_path, monkeypatch, user)


@pytest.fixture
def backend(make):
    return make()[0]


def new(backend, title, stage="request", **props):
    """An item at `stage`: made at request, then moved, since a Jira item can
    only be made at request (TCW-71 Design 4.1)."""
    item = backend.create(title, Changes(**props), stage="request", request=None)
    if stage == "request":
        return item
    backend.set_stage(item.slug.folder, stage, None)
    return backend.read(item.slug.folder)


def test_it_satisfies_the_protocol(backend):
    assert isinstance(backend, WorkBackend)


def test_create_and_read(backend):
    item = new(backend, "Add a thing!", add_tags=("bug",))
    assert item.slug.project == "tcw"
    assert item.slug.folder.endswith("add-a-thing")
    assert (item.title, item.stage, item.priority, item.tags) == (
        "Add a thing!", "request", "medium", ("bug",))
    assert backend.read(item.slug.folder) == item


def test_every_item_read_has_no_untracked_and_a_priority(backend):
    item = new(backend, "x")
    assert item.untracked == () and item.priority is not None


def test_an_unknown_folder_is_not_found(backend):
    with pytest.raises(NotFound):
        backend.read("2026-01-01-nope")
    with pytest.raises(NotFound):
        backend.update("2026-01-01-nope", Changes(title="x"))


def test_update(backend):
    item = new(backend, "x")
    updated = backend.update(item.slug.folder, Changes(priority="high",
                                                       add_tags=("docs",)))
    assert (updated.priority, updated.tags) == ("high", ("docs",))
    assert backend.read(item.slug.folder) == updated


def test_the_default_list_shows_unfinished_and_stageless_items(make):
    backend, put_stage = make()
    open_ = new(backend, "open")
    done = new(backend, "done", stage="completed")
    lost = new(backend, "lost")
    put_stage(lost.slug.folder, None)
    shown = {i.slug.folder for i in backend.list(Query())}
    assert shown == {open_.slug.folder, lost.slug.folder}
    assert backend.read(lost.slug.folder).stage is None
    every = {i.slug.folder for i in backend.list(Query(all=True))}
    assert done.slug.folder in every


def test_list_filters(backend):
    epic = new(backend, "epic")
    child = new(backend, "child", parent=epic.slug, add_tags=("docs",))
    new(backend, "other", add_tags=("bug",))
    assert [i.slug for i in backend.list(Query(parent=epic.slug))] == [child.slug]
    assert len(backend.list(Query(tags=frozenset({"docs", "bug"})))) == 2
    assert [i.slug for i in backend.list(
        Query(stages=frozenset({"request"}), tags=frozenset({"docs"})))] == [child.slug]


def test_the_tag_filter_matches_any_given_tag(backend):
    a = new(backend, "a", add_tags=("ui",))
    b = new(backend, "b", add_tags=("api", "ui"))
    c = new(backend, "c", add_tags=("api",))
    new(backend, "d")
    done = new(backend, "e", stage="completed", add_tags=("ui",))
    folders = lambda q: {i.slug.folder for i in backend.list(q)}
    assert folders(Query(tags=frozenset({"ui"}))) == {a.slug.folder, b.slug.folder}
    assert folders(Query(tags=frozenset({"ui", "api"}))) == {
        a.slug.folder, b.slug.folder, c.slug.folder}
    assert folders(Query(tags=frozenset({"ui"}), all=True)) == {
        a.slug.folder, b.slug.folder, done.slug.folder}


def test_stages_with_all_is_a_usage_error(backend):
    with pytest.raises(UsageError):
        backend.list(Query(stages=frozenset({"spec"}), all=True))


def test_lookup_of_an_unknown_name_is_none(backend):
    assert backend.lookup("NOPE-1") is None


def test_set_stage_records_its_note_as_a_comment(backend):
    item = new(backend, "x")
    assert backend.set_stage(item.slug.folder, "spec", "why") == "spec"
    assert backend.read(item.slug.folder).stage == "spec"
    assert backend.read_comments(item.slug.folder)[0].text == "why"


def test_set_stage_without_a_note_writes_no_comment(backend):
    item = new(backend, "x")
    backend.set_stage(item.slug.folder, "spec", None)
    assert backend.read_comments(item.slug.folder) == []


def test_rename_keeps_the_prefix(backend):
    # `move` takes the whole new id-path (TCW-114 Design 7.1): it returns the
    # (old, new) pair for every identifier it changed, the item's first, and
    # refuses a new last part that does not keep the old date or key.
    item = new(backend, "old words")
    prefix = item.slug.folder[: -len("old-words")]
    with pytest.raises(UsageError):
        backend.move(item.slug.folder, "2001-01-01-new-words", lambda: None)
    backend.read(item.slug.folder)        # the refusal moved nothing
    called = []
    pairs = backend.move(item.slug.folder, f"{prefix}new-words",
                         lambda: called.append(True))
    assert called == [True]
    assert [(old.folder, new.folder) for old, new in pairs] == [
        (item.slug.folder, f"{prefix}new-words")]
    assert backend.read(f"{prefix}new-words").slug.folder == f"{prefix}new-words"
    with pytest.raises(NotFound):
        backend.read(item.slug.folder)


def test_the_request(backend):
    with_request = backend.create("a", Changes(), stage="request",
                                  request="Do X.\n\nThen Y,\nand Z.")
    without = new(backend, "b")
    empty = backend.create("c", Changes(), stage="request", request="")
    assert backend.read_request(with_request.slug.folder) == "Do X.\n\nThen Y,\nand Z."
    assert backend.read_request(without.slug.folder) is None
    assert backend.read_request(empty.slug.folder) is None


def test_comments_newest_first(backend):
    folder = new(backend, "b").slug.folder
    for text in ("first", "second", "third"):
        backend.comment(folder, text)
    assert [c.text for c in backend.read_comments(folder)] == [
        "third", "second", "first"]
    assert [c.text for c in backend.read_comments(folder, limit=1)] == ["third"]


@pytest.mark.parametrize("user", ["sam", None])
def test_current_user(make, user):
    assert make(user)[0].current_user() == user


def test_only_its_own_item_folders_are_items(backend, tmp_path):
    """A folder someone else left under the work path is not an item, and
    answering that reads only the folder (the web viewer asks it while the
    backend cannot answer)."""
    item = new(backend, "Kept")
    (tmp_path / "work" / "notes").mkdir()
    (tmp_path / "work" / "2026-10-02-no-item-file").mkdir()
    assert backend.is_item_folder(item.slug.folder)
    assert not backend.is_item_folder("notes")
    assert not backend.is_item_folder("2026-10-02-no-item-file")
    assert not backend.is_item_folder("no-such-folder")


def test_a_nested_create_puts_the_folder_under_the_parents(backend, tmp_path):
    """`nest` with a parent of this backend (TCW-111 AC 9); without it the
    folder is made at the top, as before."""
    epic = new(backend, "Epic")
    part = backend.create("Part", Changes(parent=epic.slug), stage="request",
                          request=None, nest=True)
    assert part.slug.folder.startswith(epic.slug.folder + "/")
    assert (tmp_path / "work" / part.slug.folder).is_dir()
    assert backend.read(part.slug.folder).parent == epic.slug
    flat = backend.create("Flat", Changes(parent=epic.slug), stage="request",
                          request=None)
    assert "/" not in flat.slug.folder


def test_an_item_has_the_key_its_backend_knows_it_by(backend):
    """`Item.key` (TCW-270 rule 7) is the name `lookup` takes, for a nested
    item its own and not its parent's, and None where a store has no such
    names. `key_of` gives the same from the folder alone."""
    epic = new(backend, "Epic")
    part = backend.create("Part", Changes(parent=epic.slug), stage="request",
                          request=None, nest=True)
    expected = ["TCW-1", "TCW-2"] if isinstance(backend, JiraBackend) else [None, None]
    folders = [epic.slug.folder, part.slug.folder]
    assert "/" in part.slug.folder
    assert [backend.read(f).key for f in folders] == expected
    assert {i.slug.folder: i.key for i in backend.list(Query(all=True))} == \
        dict(zip(folders, expected))
    assert [type(backend).key_of(f) for f in folders] == expected
    for folder, key in zip(folders, expected):
        assert key is None or backend.lookup(key) == folder
