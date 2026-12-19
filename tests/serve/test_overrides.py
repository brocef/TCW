"""The web app and overrides by path (TCW-112 Design 4.5; AC 33, 42, 44).

`app` inherits everything from `core` (`parents: [core]`, found through
`app`'s manifest). `core`'s `cli/x` has `Status: Missing`, `Priority: P1`,
`prependedDocs: [resources/a.md]` and the description `Core body`; `app`'s
own `cli/x` holds only `Status: Supported`, with no `description.md`: AC 5's
override, with AC 7's attached document."""

from __future__ import annotations

import shutil

import pytest
import yaml

from tests.projectfiles import write_config, write_manifest
from tests.serve.test_records import assert_error, detail
from tests.statefiles import CAPABILITY_STATE, TAXONOMY_STATE, read_state, write_state
from tests.test_capabilities_rm import repo, write_cap


def state(root, path: str) -> dict:
    return read_state(root / "docs" / "capabilities" / path / CAPABILITY_STATE)


def patch(served, path: str, payload: dict):
    key = path.replace("/", "%2F")
    revision = detail(served, "capabilities", f"{key}?scope=up")["coreRevision"]
    return served.patch(f"/api/capabilities/{key}", {"revision": revision, **payload})


def tcw_show(tcw, root, path: str) -> dict:
    import json
    shown = tcw(["capabilities", "show", path, "--json"], root)
    assert shown.code == 0, shown
    return json.loads(shown.out)["capability"]


@pytest.fixture
def family(tmp_path):
    core = repo(tmp_path, "core")
    write_cap(core, "cli/x", Status="Missing", Priority="P1", body="Core body",
              prependedDocs=["resources/a.md"])
    (core / "docs" / "capabilities" / "cli" / "x" / "resources").mkdir()
    (core / "docs" / "capabilities" / "cli" / "x" / "resources" / "a.md").write_text(
        "From a.md.\n")
    write_cap(core, "cli/y", Status="Supported")
    (core / "docs" / "taxonomy").mkdir()
    app = repo(tmp_path, "app")
    (app / "docs" / "taxonomy").mkdir()
    write_config(app, "id: app\nparents:\n- core\n")
    write_manifest(app, {"core": "../core"})
    write_cap(app, "cli/x", complete=False, Status="Supported")
    return core, app


@pytest.fixture
def served(family, serve_project):
    return serve_project(family[1])


# -- AC 33 -------------------------------------------------------------------------


def test_ac33_an_override_carries_what_it_overrides(served):
    found = detail(served, "capabilities", "cli%2Fx")["capability"]
    assert (found["full-id"], found["overrides"]) == \
        ("app.capabilities/cli/x", "core.capabilities/cli/x")
    listed = {c["full-id"]: c for c in
              served.get("/api/capabilities?scope=up").json["capabilities"]}
    assert listed["app.capabilities/cli/x"]["overrides"] == "core.capabilities/cli/x"
    assert listed["core.capabilities/cli/y"]["overrides"] is None
    assert "core.capabilities/cli/x" not in listed


def test_ac33_a_patch_of_the_override_changes_apps_file(family, served):
    _, app = family
    answer = patch(served, "cli/x", {"fields": {"Lifecycle": "Stable"}})
    assert answer.status == 200, answer.body
    assert state(app, "cli/x") == {"Status": "Supported", "Lifecycle": "Stable"}


def test_ac33_a_patch_of_an_inherited_capability_is_read_only(family, served):
    core, app = family
    before = (core / "docs" / "capabilities" / "cli" / "y" / CAPABILITY_STATE).read_text()
    answer = patch(served, "cli/y", {"fields": {"Lifecycle": "Stable"}})
    assert_error(answer, 403, "read-only")
    assert "belongs to project 'core'" in answer.json["error"]
    assert (core / "docs" / "capabilities" / "cli" / "y" / CAPABILITY_STATE).read_text() \
        == before
    assert not (app / "docs" / "capabilities" / "cli" / "y").exists()


def test_ac33_a_missing_parent_answers_503(family, serve_project):
    core, app = family
    __import__("tcw.store.fs", fromlist=["_remove_clone"])._remove_clone(core)
    answer = serve_project(app).get("/api/taxonomy?scope=up")
    assert_error(answer, 503, "inherited-unavailable")
    assert "'core'" in answer.json["error"]


# -- AC 42 -------------------------------------------------------------------------


def test_ac42_clearing_a_field_of_a_project_with_no_parents(tmp_path, serve_project,
                                                            tcw):
    app = repo(tmp_path, "app")
    write_cap(app, "cli/y", Status="Supported", Priority="P1")
    served = serve_project(app)
    answer = patch(served, "cli/y", {"fields": {"Priority": None}})
    assert answer.status == 200, answer.body
    assert "Priority" in state(app, "cli/y") and state(app, "cli/y")["Priority"] is None
    assert "Priority" not in tcw_show(tcw, app, "cli/y")["fields"]
    checked = tcw(["validate"], app)
    assert "cli/y" not in checked.out, checked


def test_ac42_clearing_a_field_of_an_override_hides_the_inherited_value(family, served,
                                                                        tcw):
    _, app = family
    answer = patch(served, "cli/x", {"fields": {"Priority": None}})
    assert answer.status == 200, answer.body
    assert state(app, "cli/x") == {"Status": "Supported", "Priority": None}
    assert "Priority" not in tcw_show(tcw, app, "cli/x")["fields"]


# -- AC 44 and choice 5 --------------------------------------------------------------


def test_ac44_the_detail_gives_the_declared_description(served):
    answer = detail(served, "capabilities", "cli%2Fx")
    assert answer["capability"]["body"].startswith("From a.md.")
    assert "Core body" in answer["capability"]["body"]
    assert answer["declaredDescription"] is None


def test_ac44_a_body_edit_writes_the_declared_description_only(family, served, tcw):
    _, app = family
    answer = patch(served, "cli/x", {"body": "App body"})
    assert answer.status == 200, answer.body
    assert answer.json["declaredDescription"] == "App body"
    folder = app / "docs" / "capabilities" / "cli" / "x"
    assert (folder / "description.md").read_text() == "App body"
    body = tcw_show(tcw, app, "cli/x")["body"]
    assert body.count("From a.md.") == 1
    assert body.index("From a.md.") < body.index("App body")


def test_ac44_an_own_capability_with_attached_documents(tmp_path, serve_project, tcw):
    solo = repo(tmp_path, "solo")
    write_cap(solo, "cli/y", Status="Supported", body="Y body\n",
              prependedDocs=["resources/p.md"])
    folder = solo / "docs" / "capabilities" / "cli" / "y"
    (folder / "resources").mkdir()
    (folder / "resources" / "p.md").write_text("From p.md.\n")
    served = serve_project(solo)
    answer = detail(served, "capabilities", "cli%2Fy")
    # Trimmed as the combined body uses it, so a file ending in a newline
    # does not make the two differ (plan Step 17b).
    assert answer["declaredDescription"] == "Y body"
    changed = patch(served, "cli/y", {"body": "Y edited"})
    assert changed.status == 200, changed.body
    assert (folder / "description.md").read_text() == "Y edited"
    assert tcw_show(tcw, solo, "cli/y")["body"].count("From p.md.") == 1


def test_ac44_with_no_attached_documents_the_two_are_equal(tmp_path, serve_project):
    solo = repo(tmp_path, "solo")
    write_cap(solo, "cli/y", Status="Supported", body="Y body\n")
    answer = detail(serve_project(solo), "capabilities", "cli%2Fy")
    assert answer["declaredDescription"] == "Y body" == answer["capability"]["body"]


def test_ac44_an_empty_description_is_an_empty_declared_description(tmp_path,
                                                                    serve_project):
    solo = repo(tmp_path, "solo")
    write_cap(solo, "cli/y", Status="Supported", body="")
    served = serve_project(solo)
    assert detail(served, "capabilities", "cli%2Fy")["declaredDescription"] == ""


def test_ac44_post_and_patch_answers_carry_the_declared_description(tmp_path,
                                                                     serve_project):
    solo = repo(tmp_path, "solo")
    served = serve_project(solo)
    created = served.post("/api/capabilities", {"path": "cli/z", "body": "Z body"})
    assert created.status == 201, created.body
    assert created.json["declaredDescription"] == "Z body"
    changed = patch(served, "cli/z", {"fields": {"Lifecycle": "Stable"}})
    assert changed.json["declaredDescription"] == "Z body"


def test_choice5_an_empty_body_on_an_object_overriding_nothing(tmp_path, serve_project,
                                                               tcw):
    solo = repo(tmp_path, "solo")
    write_cap(solo, "cli/y", Status="Supported", body="Y body")
    served = serve_project(solo)
    answer = patch(served, "cli/y", {"body": ""})
    assert answer.status == 200, answer.body
    assert (solo / "docs" / "capabilities" / "cli" / "y" / "description.md"
            ).read_text() == ""
    checked = tcw(["validate"], solo)
    assert checked.code == 0, checked


def test_choice5_an_empty_body_on_an_override_falls_back(family, served, tcw):
    _, app = family
    patch(served, "cli/x", {"body": "App body"})
    answer = patch(served, "cli/x", {"body": ""})
    assert answer.status == 200, answer.body
    assert "Core body" in tcw_show(tcw, app, "cli/x")["body"]


# -- choice 6, and the revision over every chain member ---------------------------------


def test_choice6_a_patch_of_an_own_term_override_changes_only_its_file(tmp_path,
                                                                      serve_project):
    from tests.inherit import entry
    core, app = repo(tmp_path, "core"), repo(tmp_path, "app")
    for root in (core, app):
        (root / "docs" / "taxonomy").mkdir()
    entry(core, "taxonomy", "invoice")
    (core / "docs" / "taxonomy" / "invoice" / "description.md").write_text("Core text")
    write_config(app, "id: app\nparents:\n- core\n")
    write_manifest(app, {"core": "../core"})
    override = app / "docs" / "taxonomy" / "invoice"
    override.mkdir()
    write_state(override / TAXONOMY_STATE, "kind: Vocabulary\n")
    before = (core / "docs" / "taxonomy" / "invoice" / TAXONOMY_STATE).read_text()
    served = serve_project(app)
    revision = detail(served, "taxonomy", "invoice")["coreRevision"]
    answer = served.patch("/api/taxonomy/invoice",
                          {"revision": revision, "fields": {"name": "Bill"}})
    assert answer.status == 200, answer.body
    assert answer.json["term"]["full-id"] == "app.taxonomy/invoice"
    assert answer.json["term"]["name"] == "Bill"
    assert read_state(override / TAXONOMY_STATE)["name"] == "Bill"
    assert (core / "docs" / "taxonomy" / "invoice" / TAXONOMY_STATE).read_text() == before


def test_a_second_patch_with_the_same_revision_is_stale(served):
    revision = detail(served, "capabilities", "cli%2Fx")["coreRevision"]
    first = served.patch("/api/capabilities/cli%2Fx",
                         {"revision": revision, "fields": {"Lifecycle": "Stable"}})
    assert first.status == 200, first.body
    second = served.patch("/api/capabilities/cli%2Fx",
                          {"revision": revision, "fields": {"Lifecycle": "Deprecated"}})
    assert_error(second, 409, "stale-revision")


def test_the_revision_covers_the_inherited_member(family, served):
    core, _ = family
    revision = detail(served, "capabilities", "cli%2Fx")["coreRevision"]
    (core / "docs" / "capabilities" / "cli" / "x" / "description.md").write_text(
        "Core body, changed")
    answer = served.patch("/api/capabilities/cli%2Fx",
                          {"revision": revision, "fields": {"Lifecycle": "Stable"}})
    assert_error(answer, 409, "stale-revision")


# -- TCW-128: whose declaration sets a capability's Status ---------------------------


def statuses_from(served, scope: str = "") -> dict:
    """`statusFrom` of every listed capability, which its own page repeats."""
    listed = {c["full-id"]: c["statusFrom"] for c in
              served.get(f"/api/capabilities{scope}").json["capabilities"]}
    for full_id, found in listed.items():
        key = full_id.replace("/", "%2F")
        record = detail(served, "capabilities", f"{key}{scope}")["capability"]
        assert record["statusFrom"] == found, full_id
        assert "status_from" not in record
    return listed


def test_tcw128_a_status_names_the_project_that_sets_it(family, serve_project, tcw):
    core, app = family
    write_cap(app, "cli/y", complete=False, Gaps="No refunds")
    write_cap(app, "cli/none", complete=False, Gaps="No status")
    served = serve_project(app)
    assert statuses_from(served) == {
        "app.capabilities/cli/x": "app",            # sets its own
        "app.capabilities/cli/y": "core",           # inherits it
        "app.capabilities/cli/none": None}
    # Its own declaration of the same value is its own.
    assert tcw(["capabilities", "set", "cli/y", "--status", "Supported"], app).code == 0
    assert statuses_from(served)["app.capabilities/cli/y"] == "app"


def test_tcw128_a_status_two_levels_up_names_that_project(family, tmp_path,
                                                          serve_project):
    _, app = family
    write_cap(app, "cli/y", complete=False, Gaps="From app")
    kid = repo(tmp_path, "kid")
    write_config(kid, "id: kid\nparents:\n- app\n")
    write_manifest(kid, {"app": "../app"})
    write_cap(kid, "cli/y", complete=False, Gaps="From kid")
    served = serve_project(kid)
    assert statuses_from(served) == {"kid.capabilities/cli/y": "core"}
    # The parent's own capability, as the child's page shows it.
    assert statuses_from(served, "?scope=up")["app.capabilities/cli/x"] == "app"


def test_tcw128_the_command_lines_records_are_as_before(family, tcw):
    import json
    _, app = family
    shown = tcw_show(tcw, app, "cli/x")
    assert sorted(shown) == ["body", "fields", "full-id", "name", "overrides", "owner",
                             "parent", "status"]
    listed = json.loads(tcw(["capabilities", "list", "--json"], app).out)
    assert [sorted(c) for c in listed["capabilities"]] == [
        ["full-id", "name", "overrides", "owner", "parent", "status"]]


# -- TCW-247: the served project's own entries while its parent is missing ----------


def remove_project(root) -> None:
    __import__("tcw.store.fs", fromlist=["_remove_clone"])._remove_clone(root)


def write_term(root, slug: str, description: str = "", **fields) -> None:
    folder = root / "docs" / "taxonomy" / slug
    folder.mkdir(parents=True)
    (folder / TAXONOMY_STATE).write_text(yaml.safe_dump({"tcw-version": "4.0.0",
                                                         **fields}))
    (folder / "description.md").write_text(description)


def term_state(root, slug: str) -> dict:
    return read_state(root / "docs" / "taxonomy" / slug / TAXONOMY_STATE)


@pytest.fixture
def alone(family, serve_project):
    """`app` served with `core` gone: the override `cli/x`, its own complete
    `own` and `widget`, and the override `thing`, which sets no kind."""
    core, app = family
    write_term(core, "thing", name="Thing", kind="Feature",
               vocabulary=["core.taxonomy/money"])
    write_term(core, "money", name="Money", kind="Vocabulary")
    write_cap(app, "own", Status="Partial", Gaps="x", body="Own text")
    write_term(app, "widget", "A widget.", name="Widget", kind="Vocabulary")
    write_term(app, "use", "Uses it.", name="Use", kind="Feature",
               vocabulary=["app.taxonomy/widget"])
    write_term(app, "thing", name="App's thing")
    remove_project(core)
    return app, serve_project(app)


@pytest.mark.parametrize("axis,key,noun", [
    ("capabilities", "cli/x", "capability"), ("capabilities", "own", "capability"),
    ("taxonomy", "widget", "term"), ("taxonomy", "thing", "term")])
def test_tcw247_an_own_entry_opens_marked_partial(alone, tcw, axis, key, noun):
    import json
    app, served = alone
    answer = served.get(f"/api/{axis}/{key.replace('/', '%2F')}")
    assert answer.status == 200, answer.body
    record = answer.json[noun]
    shown = json.loads(tcw([axis, "show", key, "--json"], app).out)[noun]
    assert {k: record[k] for k in shown} == shown
    assert record["partial"] is True and "overrides" not in record
    assert "project 'core', which is not on this machine" in answer.json["unavailable"]


def save(served, axis: str, key: str, payload: dict, revision: str | None = None):
    path = f"/api/{axis}/{key.replace('/', '%2F')}"
    return served.patch(path, {
        "revision": revision or served.get(path).json["coreRevision"], **payload})


def test_tcw247_an_own_capability_is_saved(alone):
    app, served = alone
    old = served.get("/api/capabilities/own").json["coreRevision"]
    first = save(served, "capabilities", "own", {"fields": {"Gaps": "y"}, "body": "New"})
    assert first.status == 200, first.body
    assert "'core'" in first.json["unavailable"]
    assert state(app, "own")["Gaps"] == "y"
    assert (app / "docs/capabilities/own/description.md").read_text().strip() == "New"
    again = save(served, "capabilities", "own", {"fields": {"Gaps": "z"}},
                 first.json["coreRevision"])
    assert again.status == 200, again.body
    assert_error(save(served, "capabilities", "own", {"fields": {"Gaps": "!"}}, old),
                 409, "stale-revision")
    assert state(app, "own")["Gaps"] == "z"


def test_tcw247_an_own_term_is_saved(alone):
    app, served = alone
    old = served.get("/api/taxonomy/widget").json["coreRevision"]
    first = save(served, "taxonomy", "widget",
                 {"fields": {"labels": {"tier": "core"}}, "body": "Better."})
    assert first.status == 200, first.body
    assert "'core'" in first.json["unavailable"]
    assert term_state(app, "widget")["labels"] == {"tier": "core"}
    again = save(served, "taxonomy", "widget", {"fields": {"name": "Gadget"}},
                 first.json["coreRevision"])
    assert again.status == 200, again.body
    assert_error(save(served, "taxonomy", "widget", {"fields": {"name": "No"}}, old),
                 409, "stale-revision")
    assert term_state(app, "widget")["name"] == "Gadget"


def test_tcw247_a_revision_does_not_survive_the_parents_return(family, serve_project,
                                                               tmp_path):
    core, app = family
    served = serve_project(app)
    path = "/api/capabilities/cli%2Fx"
    whole = served.get(path).json["coreRevision"]
    shutil.move(core, tmp_path / "away")
    alone = served.get(path).json["coreRevision"]
    assert_error(save(served, "capabilities", "cli/x", {"fields": {"Gaps": "a"}}, whole),
                 409, "stale-revision")
    shutil.move(tmp_path / "away", core)
    assert_error(save(served, "capabilities", "cli/x", {"fields": {"Gaps": "b"}}, alone),
                 409, "stale-revision")
    assert "Gaps" not in state(app, "cli/x")


def test_tcw247_a_feature_is_checked_on_what_the_project_itself_says(alone):
    app, served = alone
    assert save(served, "taxonomy", "use", {"body": "Better."}).status == 200
    assert save(served, "taxonomy", "use", {"fields": {"kind": "Vocabulary"}}).status \
        == 200
    assert save(served, "taxonomy", "use", {"fields": {"kind": "Feature"}}).status == 200
    before = term_state(app, "use")
    emptied = save(served, "taxonomy", "use", {"fields": {"vocabulary": []}})
    assert_error(emptied, 400, "usage")
    assert "Feature requires at least one vocabulary ref" in emptied.json["error"]
    assert term_state(app, "use") == before


@pytest.mark.parametrize("fields", [{"vocabulary": ["app.taxonomy/widget"]},
                                    {"kind": "Feature"}])
def test_tcw247_a_kind_or_vocabulary_that_depends_on_the_parent_is_refused(alone, fields):
    app, served = alone
    before = term_state(app, "thing")
    answer = save(served, "taxonomy", "thing", {"fields": fields})
    assert_error(answer, 503, "inherited-unavailable")
    assert "'core'" in answer.json["error"]
    assert term_state(app, "thing") == before
    assert save(served, "taxonomy", "thing", {"body": "Text."}).status == 200


def test_tcw247_a_vocabulary_entry_whose_kind_is_inherited_is_refused(alone):
    """`thing` sets no kind, and is a Feature in `core`: a Feature may not
    name it, which only `core` can tell."""
    app, served = alone
    write_term(app, "later", name="Later", kind="Vocabulary",
               vocabulary=["app.taxonomy/thing"])
    for key, fields in (("use", {"vocabulary": ["app.taxonomy/thing"]}),
                        ("later", {"kind": "Feature"})):
        before = term_state(app, key)
        answer = save(served, "taxonomy", key, {"fields": fields})
        assert_error(answer, 503, "inherited-unavailable")
        assert "'core'" in answer.json["error"]
        assert term_state(app, key) == before
    # One whose own declaration says it is Vocabulary is fine.
    assert save(served, "taxonomy", "later", {"fields": {
        "kind": "Feature", "vocabulary": ["app.taxonomy/widget"]}}).status == 200


@pytest.mark.parametrize("path,status,code", [
    ("/api/capabilities/cli%2Fy", 404, "not-found"),
    ("/api/taxonomy/money", 404, "not-found"),
    ("/api/capabilities/cli%2Fy?scope=up", 503, "inherited-unavailable"),
    ("/api/capabilities/core.capabilities%2Fcli%2Fy", 503, "unreachable")])
def test_tcw247_an_entry_only_the_parent_has_cannot_be_read(alone, path, status, code):
    assert_error(alone[1].get(path), status, code)


def test_tcw247_a_parents_store_not_fetched_is_a_503_too(family, serve_project):
    """`core` is here, and the repository its taxonomy is kept in is not."""
    from nodeconfig import set_component_key
    core, app = family
    write_term(app, "widget", name="Widget", kind="Vocabulary")
    write_term(app, "use", name="Use", kind="Feature", vocabulary=["app.taxonomy/widget"])
    set_component_key(core, "taxonomy", "path", "../nowhere")
    set_component_key(core, "taxonomy", "repository",
                      {"url": "https://example.invalid/core-taxonomy.git"})
    served = serve_project(app)
    before = term_state(app, "use")
    read = served.get("/api/taxonomy/core.taxonomy%2Fmoney")
    saved = save(served, "taxonomy", "use",
                 {"fields": {"vocabulary": ["core.taxonomy/money"]}})
    for answer in (read, saved):
        assert_error(answer, 503, "unreachable")
        assert "tcw -C" in answer.json["error"]
    assert term_state(app, "use") == before


def test_tcw247_with_the_parent_here_nothing_is_unavailable(served):
    answer = served.get("/api/capabilities/cli%2Fx").json
    assert "unavailable" not in answer and "partial" not in answer["capability"]


# -- TCW-248: a child's entries while what it inherits is missing -----------------


def test_tcw248_a_childs_entries_are_listed_and_open(tmp_path, serve_project):
    from tests.families import build_family
    family = build_family(tmp_path, docs_passes="all")
    family.remove("docs")
    served = serve_project(family["shared"])
    kept = "?scope=down&project=desktop"
    listed = served.get(f"/api/capabilities{kept}")
    assert listed.status == 200, listed.body
    assert [(c["full-id"], c["partial"]) for c in listed.json["capabilities"]] == [
        ("desktop.capabilities/abc", True), ("desktop.capabilities/def", True)]
    answer = served.get(f"/api/capabilities/desktop.capabilities%2Fabc{kept}")
    assert answer.status == 200, answer.body
    assert answer.json["capability"]["owner"] == "desktop"
    assert answer.json["capability"]["partial"] is True
    assert "project 'docs', which is not on this machine" in answer.json["unavailable"]
    assert_error(served.get("/api/capabilities/desktop.capabilities%2Fabc"),
                 503, "inherited-unavailable")
    refused = served.patch("/api/capabilities/desktop.capabilities%2Fabc",
                           {"revision": answer.json["coreRevision"], "body": "x"})
    assert_error(refused, 403, "read-only")
    assert not (family["desktop"] / "docs/capabilities/abc/description.md").exists()


def test_tcw208_a_link_into_a_store_not_fetched_says_so(family, serve_project):
    """`core` is here, so the reason is not that it is another project."""
    from nodeconfig import set_component_key
    core, app = family
    set_component_key(core, "taxonomy", "path", "../nowhere")
    set_component_key(core, "taxonomy", "repository",
                      {"url": "https://example.invalid/core-taxonomy.git"})
    uri = "tcw://core.taxonomy/money"
    answer = serve_project(app).post("/api/resolve", {"uris": [uri]}).json[uri]
    assert answer["reason"] == "unresolved" and "project provision" in answer["detail"]


def test_tcw252_an_entry_opens_beside_one_whose_file_is_broken(tmp_path, serve_project):
    root = repo(tmp_path, "solo")
    write_cap(root, "one", Status="Supported")
    write_cap(root, "two", Status="Supported")
    (root / "docs/capabilities/two" / CAPABILITY_STATE).write_text("a: [\n")
    answer = serve_project(root).get("/api/capabilities/one")
    assert answer.status == 200, answer.body
    assert answer.json["capability"]["full-id"] == "solo.capabilities/one"
