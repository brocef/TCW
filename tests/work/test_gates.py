"""The records gate, the completion gate and drift (TCW-69 Design 7; AC 13, 14, 18)."""

from datetime import date

import pytest

from tcw.errors import InheritedUnavailable
from tcw.store.fs import FsCapabilitiesStore, FsProjectRegistry
from tcw.work.gates import (
    ABSENT, REMOVED, STILL_LOCAL, Declared, Invalid, Present, Route,
    Unchecked, completion_gate, drift_problems, parse_declarations, project_reader,
    records_gate, records_problems, route_capability_path,
)
from tcw.work.layout import Layout
from tcw.work.model import STAGES, Item, Slug
from tests.test_capabilities_rm import repo, write_cap
from tests.work.fake_reader import FakeReader

ALL = frozenset(s.name for s in STAGES)
SLUG = Slug("tcw", "1-thing")


@pytest.fixture
def layout(tmp_path):
    return Layout(tmp_path / "work", ALL, frozenset())


def declare(layout, text, slug=SLUG):
    path = layout.capabilities_file(slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def write_round(layout, stage, n, text=""):
    path = layout.stage_dir(SLUG, stage) / f"round-{n}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def verdict(state, judges):
    return f"---\nverdict: {state}\njudges: {judges}\n---\n"


# -- declarations -----------------------------------------------------------

def test_a_missing_file_declares_nothing(layout):
    assert parse_declarations(layout.capabilities_file(SLUG)) == Declared()
    assert records_gate(layout, SLUG, FakeReader()) == []


def test_the_full_schema_parses(layout):
    declare(layout, "new: [a/b]\nchanged: [c]\nremoved: [d]\n"
                    "taxonomy:\n  new: [t1]\n  changed: [t2]\n  removed: [t3]\n")
    declared = parse_declarations(layout.capabilities_file(SLUG))
    assert declared == Declared(new=("a/b",), changed=("c",), removed=("d",),
                                term_new=("t1",), term_changed=("t2",),
                                term_removed=("t3",))


@pytest.mark.parametrize("text", [
    "added: [a]\n",                 # the 2.x alias is gone
    "new: a\n",
    "new: [1]\n",
    "taxonomy: [a]\n",
    "taxonomy:\n  renamed: [a]\n",
    "- a\n",
    "new: [a\n",                    # unreadable YAML
])
def test_a_malformed_file_fails_the_gate_and_the_mid_work_check(layout, text):
    declare(layout, text)
    assert isinstance(parse_declarations(layout.capabilities_file(SLUG)), str)
    assert records_gate(layout, SLUG, FakeReader())
    assert records_problems(layout, SLUG, FakeReader(), finished=False)


# -- the records gate (AC 13) -------------------------------------------------

@pytest.mark.parametrize("text, reader", [
    ("new: [x/y]\n", FakeReader()),
    ("new: [x/y]\n", FakeReader({"x/y": Present("Missing")})),
    ("changed: [x/y]\n", FakeReader()),
    ("removed: [x/y]\n", FakeReader(removals={"x/y": STILL_LOCAL})),
    ("taxonomy:\n  new: [term]\n", FakeReader()),
    ("taxonomy:\n  changed: [term]\n", FakeReader()),
    ("taxonomy:\n  removed: [term]\n", FakeReader(terms={"term": Present()})),
    ("new: [x/y]\n", FakeReader({"x/y": Unchecked("child unreachable")})),
    ("removed: [x/y]\n", FakeReader(removals={"x/y": Unchecked("no ledger")})),
    ("taxonomy:\n  new: [term]\n", FakeReader(terms={"term": Unchecked("bad")})),
])
def test_records_gate_failures(layout, text, reader):
    declare(layout, text)
    assert records_gate(layout, SLUG, reader)


def test_records_gate_passes_when_everything_is_in_the_records(layout):
    declare(layout, "new: [a]\nchanged: [b]\nremoved: [c]\n"
                    "taxonomy:\n  new: [t]\n  removed: [gone]\n")
    reader = FakeReader({"a": Present("Supported"), "b": Present("Missing")},
                        terms={"t": Present()})
    assert records_gate(layout, SLUG, reader) == []


def test_the_mid_work_check_reports_only_what_is_wrong_already(layout):
    declare(layout, "new: [not-yet]\nremoved: [unchecked, still-here]\n")
    reader = FakeReader(removals={"unchecked": Unchecked("no ledger"),
                                  "still-here": STILL_LOCAL})
    problems = records_problems(layout, SLUG, reader, finished=False)
    assert len(problems) == 1 and "no ledger" in problems[0]
    assert len(records_gate(layout, SLUG, reader)) == 3


def test_an_unchecked_answer_is_reported_mid_work(layout):
    declare(layout, "new: [x]\n")
    reader = FakeReader({"x": Unchecked("project 'kid' is not reachable")})
    [problem] = records_problems(layout, SLUG, reader, finished=False)
    assert "not reachable" in problem


# -- the completion gate (AC 14) ----------------------------------------------

def test_completion_gate_needs_every_verdict_accepted(layout):
    assert completion_gate(layout, SLUG)                       # no review round
    write_round(layout, "implement", 1)
    write_round(layout, "review", 1, "no front matter")
    assert completion_gate(layout, SLUG)                       # invalid
    write_round(layout, "review", 2, verdict("accepted", 1))
    write_round(layout, "qa", 1, verdict("rejected", 1))
    assert completion_gate(layout, SLUG)                       # qa rejected
    write_round(layout, "qa", 2, verdict("accepted", 1))
    assert completion_gate(layout, SLUG) == []
    write_round(layout, "implement", 2)
    problems = completion_gate(layout, SLUG)                   # both stale now
    assert len(problems) == 2 and all("stale" in p for p in problems)


def test_completion_gate_names_the_round_to_write(layout):
    [problem, _] = completion_gate(layout, SLUG)
    assert "round-1.md" in problem


def test_an_external_verdict_stage_is_not_checked(tmp_path):
    layout = Layout(tmp_path, ALL, frozenset({"request", "qa"}))
    [problem] = completion_gate(layout, SLUG)      # review is still checked
    assert problem.startswith("review:")
    write_round(layout, "review", 1, verdict("accepted", 0))
    assert completion_gate(layout, SLUG) == []


def test_disabled_verdict_stages_are_not_checked(tmp_path):
    layout = Layout(tmp_path, ALL - {"review", "qa"}, frozenset())
    assert completion_gate(layout, SLUG) == []


# -- drift (AC 18) ------------------------------------------------------------

def item(folder, created):
    return Item(slug=Slug("tcw", folder), title=folder, stage="completed",
                created=created, priority="medium", effort=None,
                complexity=None, tags=(), assignee=None, parent=None,
                blocked_by=())


def test_drift(layout):
    first = item("1-first", date(2026, 1, 1))
    declare(layout, "new: [x/y]\n", first.slug)
    reader = FakeReader()
    [problem] = drift_problems(layout, [first], reader)
    assert (problem.kind, problem.where) == ("drift", "x/y")
    assert "1-first" in problem.message
    assert str(problem).startswith("drift: x/y: ")

    later = item("2-later", date(2026, 2, 1))
    declare(layout, "removed: [x/y]\n", later.slug)
    assert drift_problems(layout, [first, later], reader) == []

    earlier = item("0-earlier", date(2025, 12, 1))
    declare(layout, "removed: [x/y]\n", earlier.slug)
    assert len(drift_problems(layout, [first, earlier], reader)) == 1


def test_same_day_disagreement_is_ambiguous(layout):
    a, b = item("1-a", date(2026, 1, 1)), item("2-b", date(2026, 1, 1))
    declare(layout, "new: [x/y]\n", a.slug)
    declare(layout, "removed: [x/y]\n", b.slug)
    [problem] = drift_problems(layout, [a, b], FakeReader())
    assert problem.kind == "ambiguous"


def test_a_changed_path_that_is_missing_is_not_drift(layout):
    a = item("1-a", date(2026, 1, 1))
    declare(layout, "changed: [x/y]\n", a.slug)
    assert drift_problems(layout, [a], FakeReader({"x/y": Present("Missing")})) == []
    declare(layout, "new: [x/y]\n", a.slug)
    assert drift_problems(layout, [a], FakeReader({"x/y": Present("Missing")}))


def test_a_new_among_the_newest_declarations_keeps_the_missing_check(layout):
    a, b = item("1-a", date(2026, 1, 1)), item("2-b", date(2026, 1, 1))
    declare(layout, "new: [x/y]\n", a.slug)
    declare(layout, "changed: [x/y]\n", b.slug)
    assert drift_problems(layout, [a, b], FakeReader({"x/y": Present("Missing")}))


def test_one_item_declaring_both_ways_is_not_called_two_items(layout):
    a = item("1-a", date(2026, 1, 1))
    declare(layout, "new: [x/y]\nremoved: [x/y]\n", a.slug)
    [problem] = drift_problems(layout, [a], FakeReader())
    assert problem.kind == "ambiguous" and "same day" not in problem.message
    assert "tcw.work/1-a" in problem.message


def test_drift_covers_removals_terms_and_unchecked(layout):
    a = item("1-a", date(2026, 1, 1))
    declare(layout, "removed: [gone]\ntaxonomy:\n  new: [t]\n  removed: [old]\n"
                    "changed: [far]\n", a.slug)
    reader = FakeReader({"far": Unchecked("unreachable")},
                        removals={"gone": STILL_LOCAL}, terms={"old": Present()})
    problems = drift_problems(layout, [a], reader)
    assert len(problems) == 4
    assert {p.kind for p in problems} == {"drift", "unchecked"}
    assert any(p.where == "term old" for p in problems)


# -- the production reader (TCW-110 Design 6.2, AC 11, 12, 23) ---------------

def production_reader(root):
    return project_reader(root, FsProjectRegistry.open(root).require_valid())


def test_the_production_reader_reports_a_local_status(tmp_path):
    root = repo(tmp_path, "solo")
    write_cap(root, "x/y", Status="Missing")
    reader = production_reader(root)
    assert reader.capability("solo.capabilities/x/y") == Present("Missing")
    assert reader.capability("solo.capabilities/x/z") == ABSENT
    assert isinstance(reader.term("solo.taxonomy/anything"), Unchecked)


def test_the_production_reader_answers_removals(tmp_path):
    root = repo(tmp_path, "solo")
    write_cap(root, "x/y", Status="Supported")
    reader = production_reader(root)
    assert reader.removal("solo.capabilities/x/y") == STILL_LOCAL
    assert reader.removal("solo.capabilities/x/gone") == REMOVED


@pytest.mark.parametrize("ask, entry", [
    ("capability", "x/y"), ("removal", "x/y"), ("term", "t"),
    ("capability", "core/x/y"), ("term", "core/t"),
])
def test_ac11_a_3x_entry_is_invalid_naming_tcw_migrate(tmp_path, ask, entry):
    root = repo(tmp_path, "solo")
    answer = getattr(production_reader(root), ask)(entry)
    assert isinstance(answer, Invalid)
    assert "TCW 3.x reference" in answer.reason and "tcw migrate" in answer.reason


def test_ac11_the_records_gate_refuses_a_3x_entry(tmp_path, monkeypatch, capsys):
    from tcw.cli import main
    from tests.work.projects import make_project, write_item
    root = make_project(tmp_path, "p")
    folder = write_item(root, "2026-10-01-a", {"title": "a", "stage": "implement"})
    (folder / "implement").mkdir()
    (folder / "implement" / "round-1.md").write_text("Done.\n")
    (folder / "capabilities.yaml").write_text("changed: [cli/x]\n")
    monkeypatch.chdir(root)
    code = main(["work", "advance", "2026-10-01-a", "--dry-run"])
    out = "".join(capsys.readouterr())
    assert code == 3, out
    assert "cli/x: 'cli/x' is a TCW 3.x reference" in out and "tcw migrate" in out


@pytest.fixture
def app_and_server(tmp_path):
    """`app` with a child `server` holding the capability `x`."""
    from tcw.store.fs import init
    from tests.projectfiles import connect_projects
    from tests.work.projects import make_project
    app = make_project(tmp_path, "app")
    server = make_project(tmp_path, "server")
    init(["capabilities"], app)
    init(["capabilities"], server)
    write_cap(server, "x", Status="Supported")
    connect_projects(app, "children", "server")
    connect_projects(server, "parent", "app")
    return app, server


def test_ac12_an_entry_is_read_from_its_projects_ledger(app_and_server):
    app, _ = app_and_server
    reader = production_reader(app)
    assert reader.capability("server.capabilities/x") == Present("Supported")
    assert reader.capability("app.capabilities/x") == ABSENT
    assert reader.removal("server.capabilities/x") == STILL_LOCAL


def test_ac12_a_project_not_on_this_machine_could_not_be_checked(app_and_server):
    import shutil
    app, server = app_and_server
    __import__("tcw.store.fs", fromlist=["_remove_clone"])._remove_clone(server)
    answer = production_reader(app).capability("server.capabilities/x")
    assert isinstance(answer, Unchecked)
    assert answer.absent, "a project not on this machine is absent (TCW-147 case 1a)"


def test_an_unknown_project_is_invalid(app_and_server):
    app, _ = app_and_server
    answer = production_reader(app).capability("servr.capabilities/x")
    assert isinstance(answer, Invalid) and "check the spelling" in answer.reason


def test_a_project_with_no_ledger_says_to_name_the_ledgers_project(tmp_path):
    from tests.work.projects import make_project
    root = make_project(tmp_path, "p")
    answer = production_reader(root).capability("p.capabilities/x")
    assert isinstance(answer, Unchecked)
    assert answer.reason == ("this project ('p') keeps no capabilities ledger; name the "
                             "ledger's project in the entry (<project>.capabilities/x)")
    assert not answer.absent, "the project is here and keeps no ledger (case 2)"


@pytest.fixture
def app_overriding_core(tmp_path):
    """TCW-112 AC 31: `core`'s `cli/x` is `Missing`; `app` inherits it and
    has its own `cli/x` at the same path, holding only `Status: Supported`."""
    from tests.test_capabilities_rm import connect
    core = repo(tmp_path, "core")
    write_cap(core, "cli/x", Status="Missing", body="Core body")
    app = repo(tmp_path, "app")
    connect(app, core)
    write_cap(app, "cli/x", complete=False, Status="Supported")
    return core, app


def test_ac31_every_entry_routes_to_its_owners_own_ledger(app_overriding_core):
    """TCW-112 Design 7.1: whether or not `app` inherits from `core`."""
    from tcw.ids import FullId
    from tcw.locate import Locator
    _, app = app_overriding_core
    own = FsCapabilitiesStore.open(app)
    route = route_capability_path("core.capabilities/cli/x", own=own,
                                  project_id="app", locator=Locator.of(app),
                                  project_root=app)
    assert route.full_id == FullId("core", "capabilities", "cli/x")
    assert route.store.project_id == "core" and route.store is not own


def test_ac31_the_gate_reads_each_owners_own_object(app_overriding_core, layout):
    _, app = app_overriding_core
    reader = production_reader(app)
    assert reader.capability("app.capabilities/cli/x") == Present("Supported")
    assert reader.capability("core.capabilities/cli/x") == Present("Missing")
    declare(layout, "changed: [app.capabilities/cli/x]\n")
    assert records_gate(layout, SLUG, reader) == []
    declare(layout, "new: [core.capabilities/cli/x]\n")
    [problem] = records_gate(layout, SLUG, reader)
    assert "still Missing" in problem


def test_ac31_a_removed_override_passes_though_the_original_exists(app_overriding_core,
                                                                   layout):
    _, app = app_overriding_core
    FsCapabilitiesStore.open(app).reset("cli/x")
    reader = production_reader(app)
    assert reader.removal("app.capabilities/cli/x") == REMOVED
    assert reader.capability("app.capabilities/cli/x") == ABSENT
    declare(layout, "removed: [app.capabilities/cli/x]\n")
    assert records_gate(layout, SLUG, reader) == []


def test_ac31_an_owner_not_on_this_machine_is_not_checked_never_absent(
        app_overriding_core, layout):
    import shutil
    core, app = app_overriding_core
    __import__("tcw.store.fs", fromlist=["_remove_clone"])._remove_clone(core)
    reader = production_reader(app)
    assert isinstance(reader.capability("core.capabilities/cli/x"), Unchecked)
    declare(layout, "changed: [core.capabilities/cli/x]\n")
    [problem] = records_gate(layout, SLUG, reader)
    assert "could not be checked" in problem and "not in the ledger" not in problem


def test_ac31_an_own_override_whose_parent_is_missing_is_not_checked(
        app_overriding_core):
    """Its combined Status needs `core` (Design 7.1): unchecked, not absent."""
    import shutil
    core, app = app_overriding_core
    __import__("tcw.store.fs", fromlist=["_remove_clone"])._remove_clone(core)
    answer = production_reader(app).capability("app.capabilities/cli/x")
    assert isinstance(answer, Unchecked)
    assert answer.absent, "a missing inherited project is absent (TCW-147 case 1c)"
    assert isinstance(answer.cause, InheritedUnavailable)
    assert answer.cause.reason == "missing"
    assert production_reader(app).removal("app.capabilities/cli/x") == STILL_LOCAL


def test_an_inherited_project_with_unreadable_parents_is_not_absent(
        app_overriding_core):
    """TCW-147 case 1d: `core` is here but its configuration is not valid
    YAML, so its parent links cannot be read. The same exception type as case
    1c, so `absent` must come from its `reason`, not its type."""
    core, app = app_overriding_core
    (core / ".tcw" / "tcw-config.yaml").write_text("a: [unterminated\n")
    answer = production_reader(app).capability("app.capabilities/cli/x")
    assert isinstance(answer, Unchecked), answer
    assert not answer.absent
    assert isinstance(answer.cause, InheritedUnavailable)
    assert answer.cause.reason == "unreadable"


def test_another_project_with_no_ledger_is_not_absent(tmp_path):
    """TCW-147 case 3: the project is here and keeps no ledger."""
    from tests.projectfiles import write_manifest
    from tests.work.projects import make_project
    app = make_project(tmp_path, "app", config={})
    make_project(tmp_path, "noledger", config={})
    write_manifest(app, {"noledger": "../noledger"})
    answer = production_reader(app).capability("noledger.capabilities/x")
    assert isinstance(answer, Unchecked), answer
    assert "keeps no capabilities ledger" in answer.reason
    assert not answer.absent


def test_an_unreadable_ledger_is_not_absent(app_and_server):
    """TCW-147 case 4: the ledger is here and broken."""
    _, server = app_and_server
    state = server / "docs" / "capabilities" / "x" / "tcw-capability.yaml"
    assert state.is_file()
    state.write_text("a: [unterminated\n")
    app, _ = app_and_server
    answer = production_reader(app).capability("server.capabilities/x")
    assert isinstance(answer, Unchecked), answer
    assert not answer.absent


def _ledger_in_an_unfetched_repository(tmp_path):
    """A project `far` whose capabilities store is declared in a repository
    not provisioned here (as `tests/test_tree_inheritance.py` builds AC 18's
    `core`), and a project `app` that places it in its manifest."""
    from tests.projectfiles import write_manifest
    from tests.test_tree_inheritance import project
    far = project(tmp_path, "far", stores=("taxonomy",), config=(
        "capabilities:\n  repository:\n"
        "    url: https://example.invalid/far-capabilities.git\n"))
    app = project(tmp_path, "app")
    write_manifest(app, {"far": "../far"})
    return app, far


def test_a_ledger_in_an_unfetched_repository_is_absent(tmp_path):
    """TCW-147 case 1b, AC 2: named from another project, and named by the
    project itself, whose answer must give the store's own reason rather
    than say the project keeps no ledger."""
    from tcw.store.base import StoreNotProvisioned
    app, far = _ledger_in_an_unfetched_repository(tmp_path)
    with pytest.raises(StoreNotProvisioned):
        FsCapabilitiesStore.open(far)
    answer = production_reader(app).capability("far.capabilities/x")
    assert isinstance(answer, Unchecked), answer
    assert answer.absent
    own = production_reader(far).capability("far.capabilities/x")
    assert isinstance(own, Unchecked), own
    assert "has not been provisioned here" in own.reason, own.reason
    assert "keeps no capabilities ledger" not in own.reason
    assert own.absent


def test_a_taxonomy_in_an_unfetched_repository_is_absent_for_its_own_term(tmp_path):
    """Case 1b for a term of the item's own project."""
    from tests.test_tree_inheritance import project
    far = project(tmp_path, "far", stores=("capabilities",), config=(
        "taxonomy:\n  repository:\n"
        "    url: https://example.invalid/far-taxonomy.git\n"))
    answer = production_reader(far).term("far.taxonomy/t")
    assert isinstance(answer, Unchecked), answer
    assert "has not been provisioned here" in answer.reason, answer.reason
    assert answer.absent


def test_a_term_of_a_project_not_extended_is_read_from_its_own_taxonomy(tmp_path):
    from tests.inherit import entry
    from tests.projectfiles import connect_projects
    from tests.work.projects import make_project
    from tcw.store.fs import init
    app = make_project(tmp_path, "app", config={})
    core = make_project(tmp_path, "core", config={})
    init(["taxonomy"], core)
    entry(core, "taxonomy", "term")
    connect_projects(app, "parent", "core", inherit="none")
    reader = production_reader(app)
    assert reader.term("core.taxonomy/term") == Present()
    assert reader.term("core.taxonomy/missing") == ABSENT


def test_a_term_of_a_project_not_on_this_machine_could_not_be_checked(tmp_path):
    import shutil
    from tests.projectfiles import write_manifest
    from tests.work.projects import make_project
    app = make_project(tmp_path, "app", config={})
    make_project(tmp_path, "core", config={})
    write_manifest(app, {"core": "../core"})
    shutil.rmtree(tmp_path / "core")
    answer = production_reader(app).term("core.taxonomy/term")
    assert isinstance(answer, Unchecked)
    assert answer.absent, "case 1a, for a term"


def test_problem_level():
    """TCW-147: the one classification `tcw validate` and `--remote` use."""
    from tcw.work.gates import _unchecked, problem_level
    assert problem_level(_unchecked("x", Unchecked("r", absent=True))) == "unresolved"
    assert problem_level(_unchecked("x", Unchecked("r"))) == "error"
    assert problem_level("x: declared new but not in the ledger") == "error"


def test_the_gate_still_refuses_an_entry_into_a_missing_project(app_and_server, layout):
    """TCW-147 Goal 4 (AC 8): `tcw validate` reports it as unresolved, but
    the records gate still refuses it."""
    import shutil
    app, server = app_and_server
    __import__("tcw.store.fs", fromlist=["_remove_clone"])._remove_clone(server)
    declare(layout, "changed: [server.capabilities/x]\n")
    [problem] = records_gate(layout, SLUG, production_reader(app))
    assert "server.capabilities/x" in problem and "could not be checked" in problem


@pytest.mark.parametrize("text", ["new: [x/y]\n", "changed: [x/y]\n", "removed: [x/y]\n",
                                  "taxonomy:\n  removed: [t]\n"])
def test_every_list_reports_a_3x_entry_even_mid_work(tmp_path, text):
    root = repo(tmp_path, "solo")
    layout = Layout(tmp_path / "work", ALL, frozenset())
    declare(layout, text)
    [problem] = records_problems(layout, SLUG, production_reader(root), finished=False)
    assert "TCW 3.x reference" in problem and "tcw migrate" in problem


# -- TCW-208: an owner whose parent's ledger is not on this machine ----------------------


def _owner_inheriting_from(tmp_path, config: str, stores=("taxonomy",)):
    from tests.projectfiles import write_manifest
    from tests.test_tree_inheritance import capability, inherits, project
    core = project(tmp_path, "core", stores=stores, config=config)
    far = project(tmp_path, "far")
    capability(far, "cli/x", Status="Supported")       # its name is core's to give
    inherits(far, core)
    app = project(tmp_path, "app")
    write_manifest(app, {"far": "../far", "core": "../core"})
    return app, core


def test_tcw208_an_owner_whose_parents_ledger_is_not_fetched_is_absent(tmp_path):
    from tcw.work.gates import _unchecked, problem_level
    app, _ = _owner_inheriting_from(tmp_path, (
        "capabilities:\n  repository:\n"
        "    url: https://example.invalid/core-capabilities.git\n"))
    answer = production_reader(app).capability("far.capabilities/cli/x")
    assert isinstance(answer, Unchecked), answer
    assert "whose capabilities store cannot be read here" in answer.reason
    assert "has not been provisioned here" in answer.reason
    assert answer.absent
    assert problem_level(_unchecked("far.capabilities/cli/x", answer)) == "unresolved"


def test_tcw208_an_owner_whose_parents_ledger_is_declared_wrongly_is_not(tmp_path):
    app, _ = _owner_inheriting_from(tmp_path, "capabilities:\n  repository:\n    url: 7\n")
    answer = production_reader(app).capability("far.capabilities/cli/x")
    assert isinstance(answer, Unchecked), answer
    assert not answer.absent


# -- TCW-5: a token for a record's own content --------------------------------------------


def test_tcw5_a_revision_follows_the_records_own_content(tmp_path):
    root = repo(tmp_path, "solo")
    write_cap(root, "x/y", Status="Missing")
    name = ("capabilities", "solo.capabilities/x/y")
    first = production_reader(root).revision(*name)
    assert first and first == production_reader(root).revision(*name)
    write_cap(root, "x/y", Status="Supported")
    second = production_reader(root).revision(*name)
    [folder] = [p for p in (root / "docs/capabilities").rglob("y") if p.is_dir()]
    (folder / "description.md").write_text("What it does now.\n")
    assert len({first, second, production_reader(root).revision(*name)}) == 3
    # TCW's own version stamp is no one's edit.
    third = production_reader(root).revision(*name)
    state = folder / "tcw-capability.yaml"
    state.write_text("tcw-version: 4.0.99\n" + "".join(
        line for line in state.read_text().splitlines(keepends=True)
        if not line.startswith("tcw-version")))
    assert production_reader(root).revision(*name) == third
    for absent in ("solo.capabilities/x/z", "nowhere.capabilities/x", "x/y"):
        assert production_reader(root).revision("capabilities", absent) is None
    assert production_reader(root).revision("taxonomy", "solo.taxonomy/t") is None


@pytest.mark.parametrize("namespace", ["capabilities", "taxonomy"])
def test_tcw5_a_parents_edit_does_not_change_an_overrides_revision(tmp_path, namespace):
    from tests.test_tree_inheritance import capability, inherits, project, term
    core, app = project(tmp_path, "core"), project(tmp_path, "app")
    write, name = (capability, "cli/x") if namespace == "capabilities" else (term, "money")
    fields = {"Status": "Supported"} if namespace == "capabilities" \
        else {"kind": "Vocabulary"}
    write(core, name, name="X", description="One.", **fields)
    write(app, name, description="Ours.")
    inherits(app, core)
    ask = lambda project: production_reader(app).revision(namespace, f"{project}.{namespace}/{name}")
    before, parents = ask("app"), ask("core")
    assert before and parents
    write(core, name, name="X", description="Two.", **fields)
    assert (ask("app") == before, ask("core") == parents) == (True, False)


def test_tcw5_the_gate_reads_the_starts_file(layout):
    declare(layout, "changed: [solo.capabilities/x]\n")
    reader = FakeReader(capabilities={"solo.capabilities/x": Present("Supported")},
                        revisions={("capabilities", "solo.capabilities/x"): "r"})
    layout.starts_file(SLUG).write_text(
        "schema: 1\nrevisions:\n  solo.capabilities/x: r\n")
    assert records_problems(layout, SLUG, reader, finished=False) == []
    [problem] = records_problems(layout, SLUG, reader, finished=True)
    assert "declared changed, but in this checkout it is as it was" in problem
    layout.starts_file(SLUG).write_text("schema: 9\n")
    assert records_problems(layout, SLUG, reader, finished=False) == []
    [problem] = records_problems(layout, SLUG, reader, finished=True)
    assert problem.startswith("capabilities-start.yaml: ")


def test_tcw5_another_form_of_the_same_record_is_not_a_change(tmp_path):
    """What TCW's own rewriting does: other spacing, or the other layout."""
    from tcw.cli import main
    root = repo(tmp_path, "solo")
    write_cap(root, "x/y", Status="Missing", body="What it does.")
    name = ("capabilities", "solo.capabilities/x/y")
    first = production_reader(root).revision(*name)
    [state] = (root / "docs/capabilities").rglob("tcw-capability.yaml")
    state.write_text(state.read_text().replace("Status: Missing", "Status:   'Missing'"))
    assert production_reader(root).revision(*name) == first
    assert main(["-C", str(root), "project", "convert-records", "--to", "front-matter"]) == 0
    assert not state.exists()
    assert production_reader(root).revision(*name) == first


def test_tcw5_an_attachment_is_part_of_the_record(tmp_path):
    root = repo(tmp_path, "solo")
    write_cap(root, "x/y", Status="Missing")
    name = ("capabilities", "solo.capabilities/x/y")
    seen = {production_reader(root).revision(*name)}
    [state] = (root / "docs/capabilities").rglob("tcw-capability.yaml")
    notes = state.parent / "resources" / "notes.md"
    notes.parent.mkdir()
    for text in ("One.", "Two."):
        notes.write_text(text)
        seen.add(production_reader(root).revision(*name))
    assert len(seen) == 3


def test_tcw5_the_revision_counts_what_is_said_and_not_how(tmp_path):
    root = repo(tmp_path, "solo")
    write_cap(root, "x/y", Status="Missing", body="What it does.")
    name = ("capabilities", "solo.capabilities/x/y")
    [state] = (root / "docs/capabilities").rglob("tcw-capability.yaml")
    ask = lambda: production_reader(root).revision(*name)
    version, rest = state.read_text().split("\n", 1)
    state.write_text(f"{version}\nPriority: P1\nSince: 2026-01-01\n{rest}")
    first = ask()
    assert first
    state.write_text(f"{version}\n{rest}Since: 2026-01-01\nPriority: P1\n")
    (state.parent / "description.md").write_text("\nWhat it does.\n\n")
    assert ask() == first
    (state.parent / "resources").mkdir()
    (state.parent / "resources" / "a.md").write_text("A")
    second = ask()
    (state.parent / "resources" / "a.md").rename(state.parent / "resources" / "b.md")
    assert len({first, second, ask()}) == 3


@pytest.mark.parametrize("damage", [
    lambda text: text.split("\n", 1)[1],                     # no version
    lambda text: "tcw-version: 99.0.0\n" + text.split("\n", 1)[1],
    lambda text: text + "on: 1\n",                           # a key that is no text
])
def test_tcw5_a_record_this_tcw_cannot_read_has_no_revision(tmp_path, damage):
    root = repo(tmp_path, "solo")
    write_cap(root, "x/y", Status="Missing")
    [state] = (root / "docs/capabilities").rglob("tcw-capability.yaml")
    state.write_text(damage(state.read_text()))
    assert production_reader(root).revision("capabilities", "solo.capabilities/x/y") is None


def test_tcw5_an_impossible_date_is_a_malformed_file(layout):
    """PyYAML raises a plain `ValueError` for one."""
    from tcw.work.gates import parse_declarations, read_starts
    for path, read in ((layout.capabilities_file(SLUG), parse_declarations),
                       (layout.starts_file(SLUG), read_starts)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("changed: [2026-13-45]\n")
        assert "cannot be read" in read(path), path
