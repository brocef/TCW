"""An `extends` entry is converted also when a project far above cannot be
asked whether it already passes it."""

from __future__ import annotations

import shutil

import pytest
import yaml

from tests.migrate.test_migrate_overrides import migrate
from tests.objectcli import tcw  # noqa: F401  (a fixture)

#: `p`'s upstream `n0` has an upstream of its own, `n1`, which a run in `c0`
#: does not read. `c0` extends its sibling `c1`.
FAMILY = {
    "n1": "id: n1\n",
    "n0": "id: n0\nprojects:\n  upstream:\n    n1: ../n1\n",
    "p": "id: p\nprojects:\n  children:\n    c0: ../c0\n    c1: ../c1\n"
         "  upstream:\n    n0: ../n0\n",
    "c1": "id: c1\nprojects:\n  parent:\n    p: ../p\n",
    "c0": "id: c0\nprojects:\n  parent:\n    p: ../p\n{axis}:\n  extends: [c1]\n",
}


@pytest.mark.parametrize("axis", ["taxonomy", "capabilities"])
@pytest.mark.parametrize("order", [("c0", "c1", "p", "n0", "n1"), ("n1", "n0", "p", "c1", "c0")],
                         ids=["child first", "parents first"])
def test_what_a_project_extends_is_a_parent_in_either_order(tcw, tmp_path, axis, order):  # noqa: F811
    for name, text in FAMILY.items():
        (tmp_path / name / "docs" / axis).mkdir(parents=True)
        (tmp_path / name / "tcw-config.yaml").write_text(text.replace("{axis}", axis))
    for name in order:
        migrate(tcw, tmp_path / name)
    config = yaml.safe_load((tmp_path / "c0/.tcw/tcw-config.yaml").read_text())
    assert config["parents"] == ["p", {"id": "c1", "inherit": [axis]}]
    checked = tcw(["validate"], tmp_path / "c0")
    assert checked.code == 0, checked


@pytest.mark.parametrize("order", [("c0", "c1", "p", "u", "top"), ("top", "u", "p", "c1", "c0")],
                         ids=["child first", "parents first"])
def test_a_parent_of_its_own_upstream_is_not_read_either(tcw, tmp_path, order):  # noqa: F811
    """A run never goes past an upstream entry of the project it migrates, so
    `top` is not read in either order."""
    family = {"top": "id: top\n", "u": "id: u\nprojects:\n  parent:\n    top: ../top\n",
              "p": "id: p\nprojects:\n  children:\n    c0: ../c0\n    c1: ../c1\n",
              "c1": FAMILY["c1"],
              "c0": "id: c0\nprojects:\n  parent:\n    p: ../p\n  upstream:\n    u: ../u\n"
                    "taxonomy:\n  extends: [u, c1]\n"}
    for name, text in family.items():
        (tmp_path / name / "docs" / "taxonomy").mkdir(parents=True)
        (tmp_path / name / "tcw-config.yaml").write_text(text)
    for name in order:
        migrate(tcw, tmp_path / name)
    config = yaml.safe_load((tmp_path / "c0/.tcw/tcw-config.yaml").read_text())
    links = {entry if isinstance(entry, str) else entry["id"] for entry in config["parents"]}
    assert links == {"p", "u", "c1"}


def test_a_far_project_that_is_not_there_does_not_take_the_parent_away(tcw, tmp_path):  # noqa: F811
    for name, text in FAMILY.items():
        (tmp_path / name / "docs" / "taxonomy").mkdir(parents=True)
        (tmp_path / name / "tcw-config.yaml").write_text(text.replace("{axis}", "taxonomy"))
    shutil.rmtree(tmp_path / "n1")
    migrate(tcw, tmp_path / "c0")
    config = yaml.safe_load((tmp_path / "c0/.tcw/tcw-config.yaml").read_text())
    assert config["parents"] == ["p", {"id": "c1", "inherit": ["taxonomy"]}]


# ── TCW-211: the projects above an upstream project ─────────────────────────

def passing(project_id: str, *upstreams: str) -> str:
    """A 3.x project that passes on the capabilities of its `upstreams`."""
    if not upstreams:
        return f"id: {project_id}\n"
    return (f"id: {project_id}\nprojects:\n  upstream:\n"
            + "".join(f"    {u}: ../{u}\n" for u in upstreams)
            + f"capabilities:\n  extends: [{', '.join(upstreams)}]\n")


#: `app` lists `hi` after `under`, which reaches `hi` through `wide`.
ABOVE = {"hi": passing("hi"), "wide": passing("wide", "hi"), "under": passing("under", "wide"),
         "app": passing("app", "under", "hi")}


def write(tmp_path, family: dict[str, str]) -> None:
    for name, text in family.items():
        (tmp_path / name / "docs/capabilities").mkdir(parents=True)
        (tmp_path / name / "tcw-config.yaml").write_text(text)


def parents_of(tmp_path, name: str) -> list[str]:
    config = yaml.safe_load((tmp_path / name / ".tcw/tcw-config.yaml").read_text())
    return [entry if isinstance(entry, str) else entry["id"] for entry in config["parents"]]


def family_of(folder):
    from tcw.migrate.family import read_family
    data = yaml.safe_load((folder / "tcw-config.yaml").read_text())
    return read_family(folder, data["id"], data)


@pytest.mark.parametrize("order", [("app", "under", "wide", "hi"), ("hi", "wide", "under", "app"),
                                   ("under", "app", "hi", "wide"), ("wide", "app", "hi", "under")],
                         ids="-".join)
def test_the_parents_are_in_the_order_tcw_4_asks_for_in_every_order_of_the_runs(
        tcw, tmp_path, order):  # noqa: F811
    write(tmp_path, ABOVE)
    said = {name: migrate(tcw, tmp_path / name).err for name in order}
    assert parents_of(tmp_path, "app") == ["hi", "under"]
    named = {name for name in ABOVE if f"'{name}' is still a TCW 3.x project" in said["app"]}
    later = set(order[order.index("app") + 1:])
    # TCW 4 reads nothing above a project that is still 3.x, and the run
    # names those above it too.
    assert named == later
    assert "A12" not in said["app"]
    checked = tcw(["validate"], tmp_path / "app")
    assert "0 errors, 0 warnings, 0 unresolved" in checked.out + checked.err, checked


def test_a_project_above_an_upstream_one_is_found_only_by_who_can_go_without_it(tmp_path):
    write(tmp_path, {**ABOVE, "app": passing("app", "under"),
                     "wide": passing("wide", "hi") + "", "kid": "id: kid\n"})
    config = tmp_path / "wide/tcw-config.yaml"
    config.write_text(config.read_text().replace(
        "projects:\n", "projects:\n  children:\n    kid: ../kid\n"))
    family = family_of(tmp_path / "app")
    assert family.member("hi", "C14", "tcw-config.yaml") is None
    assert family.quiet("hi").folder.name == "hi"
    assert family.quiet("wide").folder.name == "wide"
    # Neither a child of a project above, nor any of them where a run must
    # read the project, or names it.
    assert family.quiet("kid") is None
    assert (family.place("hi"), family.place("wide")) == (None, None)
    assert family.member("hi", "C14", "tcw-config.yaml") is None
    assert family.blockers == []


def test_a_parent_above_an_upstream_one_is_found_where_its_manifest_places_it(tmp_path):
    """`under` and `wide` are on TCW 4; `hi` is in a folder no search finds."""
    write(tmp_path, {"app": passing("app", "under"), "far/hi": passing("hi")})
    for name, above, at in (("under", "wide", "../wide"), ("wide", "hi", "../far/hi")):
        folder = tmp_path / name / ".tcw"
        folder.mkdir(parents=True)
        (folder / "tcw-config.yaml").write_text(
            f"tcw-version: 4.0.0\nid: {name}\nparents:\n- {above}\n")
        (folder / "tcw-manifest.yaml").write_text(
            f"tcw-version: 4.0.0\nprojects:\n  {above}:\n    path: {at}\n")
    family = family_of(tmp_path / "app")
    assert family.quiet("hi").folder.resolve() == (tmp_path / "far/hi").resolve()
    assert family.quiet("nobody") is None and family.blockers == []


def test_a_loop_above_an_upstream_project_ends(tmp_path):
    write(tmp_path, {"app": passing("app", "under"), "under": passing("under", "wide"),
                     "wide": passing("wide", "under", "app")})
    family = family_of(tmp_path / "app")
    assert family.quiet("nobody") is None
    assert set(family.above) == {"wide"}


def test_a_term_of_a_project_above_an_upstream_one_is_named_by_its_project(tcw, tmp_path):  # noqa: F811
    """TCW 3's taxonomy store read what an upstream project extends in turn,
    and refused a short reference to a term that two projects have."""
    for twice in (False, True):
        base = tmp_path / ("twice" if twice else "once")
        for name, text in {
                "wide": "id: wide\n",
                "under": "id: under\nprojects:\n  upstream:\n    wide: ../wide\n"
                         "taxonomy:\n  extends: [wide]\n",
                "app": "id: app\nprojects:\n  upstream:\n    under: ../under\n"
                       "taxonomy:\n  extends: [under]\n"}.items():
            (base / name / "docs/taxonomy").mkdir(parents=True)
            (base / name / "tcw-config.yaml").write_text(text)
        terms = [("wide", "till", ""), ("app", "shop", "relatesTo: [till]\n")]
        for project, term, more in terms + [("under", "till", "")] * twice:
            folder = base / project / "docs/taxonomy" / term
            folder.mkdir()
            (folder / "meta.yaml").write_text(f"name: {term}\nkind: Vocabulary\n{more}")
            (folder / "description.md").write_text("x\n")
        done = tcw(["migrate", "--no-jira"], base / "app")
        if twice:
            assert done.code == 3 and "B10" in done.err and "(under, wide)" in done.err, done
            continue
        assert done.code == 0, done
        written = yaml.safe_load((base / "app/docs/taxonomy/shop/tcw-taxonomy.yaml").read_text())
        assert written["relatesTo"] == ["wide.taxonomy/till"]


def build(base, projects: dict[str, str], terms: dict[str, str] | None = None) -> None:
    """Each 3.x project of `projects` (folder to configuration), and each
    term of `terms` (`folder/term` to more lines of its record)."""
    for folder, text in projects.items():
        for store in ("taxonomy", "capabilities"):
            (base / folder / "docs" / store).mkdir(parents=True)
        (base / folder / "tcw-config.yaml").write_text(text)
    for at, more in (terms or {}).items():
        folder = max((f for f in projects if at.startswith(f"{f}/")), key=len)
        made = base / folder / "docs/taxonomy" / at[len(folder) + 1:]
        made.mkdir()
        (made / "meta.yaml").write_text(f"name: {made.name}\nkind: Vocabulary\n{more}")
        (made / "description.md").write_text("x\n")


def relates_to(base) -> list[str]:
    return yaml.safe_load((base / "app/docs/taxonomy/shop/tcw-taxonomy.yaml").read_text())["relatesTo"]


SHOP = {"app/shop": "relatesTo: [till]\n"}


def test_a_plain_parent_of_an_upstream_project_makes_no_reference_ambiguous(tcw, tmp_path):  # noqa: F811
    """TCW 3 read nothing from `wide`, which `under` did not extend. Once
    `under` is on TCW 4, its file does not say so."""
    build(tmp_path, {
        "app": "id: app\nprojects:\n  upstream:\n    under: ../under\ntaxonomy:\n  extends: [under]\n",
        "under": "id: under\nprojects:\n  parent:\n    wide: ../wide\n",
        "wide": "id: wide\nprojects:\n  children:\n    under: ../under\n",
    }, {**SHOP, "under/till": "", "wide/till": ""})
    item = tmp_path / "app/docs/work/2026-10-01-a"
    item.mkdir(parents=True)
    (item / "item.yaml").write_text("title: A\nstage: request\npriority: medium\n")
    (item / "capabilities.yaml").write_text("taxonomy:\n  changed:\n  - till\n")
    (tmp_path / "app/docs/taxonomy/shop/description.md").write_text("See [it](tcw://T/till).\n")
    for name in ("wide", "under", "app"):
        migrate(tcw, tmp_path / name)
    assert relates_to(tmp_path) == ["under.taxonomy/till"]
    assert yaml.safe_load((item / "capabilities.yaml").read_text())["taxonomy"] == {
        "changed": ["under.taxonomy/till"]}
    assert "(tcw://under.taxonomy/till)" in (
        tmp_path / "app/docs/taxonomy/shop/description.md").read_text()


def test_a_term_two_plain_parents_have_still_stops_the_run(tcw, tmp_path):  # noqa: F811
    """No project that TCW 3 surely read has the term, so nothing decides."""
    build(tmp_path, {
        "app": "id: app\nprojects:\n  upstream:\n    under: ../under\ntaxonomy:\n  extends: [under]\n",
        "under": "id: under\nprojects:\n  parent:\n    wide: ../wide\n    hub: ../hub\n",
        "wide": "id: wide\nprojects:\n  children:\n    under: ../under\n",
        "hub": "id: hub\nprojects:\n  children:\n    under: ../under\n",
    }, {**SHOP, "hub/till": "", "wide/till": ""})
    for name in ("wide", "hub", "under"):
        migrate(tcw, tmp_path / name)
    assert "(hub, wide)" in migrate(tcw, tmp_path / "app", 3).err


@pytest.mark.parametrize("order", [("app", "libs/deep", "libs/wide", "libs/under"),
                                   ("libs/deep", "libs/wide", "libs/under", "app")],
                         ids=["child first", "parents first"])
def test_a_project_only_such_a_reference_names_gets_a_manifest_entry(tcw, tmp_path, order):  # noqa: F811
    """`deep` is beside `under` and not beside `app`, so TCW 4's search from
    `app` does not find it."""
    build(tmp_path, {
        "app": "id: app\nprojects:\n  upstream:\n    under: ../libs/under\ntaxonomy:\n  extends: [under]\n",
        "libs/under": "id: under\nprojects:\n  upstream:\n    wide: ../wide\ntaxonomy:\n  extends: [wide]\n",
        "libs/wide": "id: wide\nprojects:\n  upstream:\n    deep: ../deep\ntaxonomy:\n  extends: [deep]\n",
        "libs/deep": "id: deep\n",
    }, {**SHOP, "libs/deep/till": ""})
    for name in order:
        migrate(tcw, tmp_path / name)
    assert relates_to(tmp_path) == ["deep.taxonomy/till"]
    manifest = yaml.safe_load((tmp_path / "app/.tcw/tcw-manifest.yaml").read_text())
    assert manifest["projects"]["deep"] == {"path": "../libs/deep"}
    checked = tcw(["validate"], tmp_path / "app")
    assert "0 errors, 0 warnings, 0 unresolved" in checked.out + checked.err, checked


@pytest.mark.parametrize("far", [True, False], ids=["above an upstream", "in the hub"])
def test_an_entry_for_a_missing_folder_leaves_the_project_to_the_next(tcw, tmp_path, far):  # noqa: F811
    """The first entry that names `low`'s way up leads nowhere; another one
    places it."""
    if far:
        family = {"app": passing("app", "under", "other", "low"),
                  "under": passing("under", "mid").replace("../mid", "../gone/mid"),
                  "other": passing("other", "mid"), "mid": passing("mid", "low"), "low": passing("low")}
    else:
        family = {"hub": "id: hub\nprojects:\n  children:\n    app: ../app\n  upstream:\n    mid: ../gone/mid\n",
                  "app": passing("app", "under", "low").replace(
                      "projects:\n", "projects:\n  parent:\n    hub: ../hub\n"),
                  "under": passing("under", "mid"), "mid": passing("mid", "low"), "low": passing("low")}
    build(tmp_path, family)
    migrate(tcw, tmp_path / "app")
    parents = parents_of(tmp_path, "app")
    assert parents.index("low") < parents.index("under")


def test_a_reference_still_needs_the_folder_its_own_family_names(tmp_path):
    """A project found only above is still B5 where the run must read it."""
    build(tmp_path, {
        "hub": "id: hub\nprojects:\n  children:\n    app: ../app\n  upstream:\n    mid: ../gone/mid\n",
        "app": passing("app", "under").replace("projects:\n", "projects:\n  parent:\n    hub: ../hub\n"),
        "under": passing("under", "mid"), "mid": passing("mid")})
    family = family_of(tmp_path / "app")
    assert family.quiet("mid").folder.name == "mid" and family.blockers == []
    assert family.member("mid", "C14", "tcw-config.yaml") is None
    assert [b.code for b in family.blockers] == ["B5"]


def test_what_a_project_far_above_extends_need_not_be_here(tcw, tmp_path):  # noqa: F811
    build(tmp_path, {
        "app": passing("app", "under").replace("capabilities", "    gone: ../gone\ncapabilities"),
        "under": passing("under", "wide"),
        "wide": "id: wide\nprojects:\n  parent:\n    hub: ../hub\ncapabilities:\n  extends: [gone]\n",
        "hub": "id: hub\nprojects:\n  children:\n    wide: ../wide\n  upstream:\n    gone: ../gone\n"})
    migrate(tcw, tmp_path / "app")
    assert parents_of(tmp_path, "app") == ["under", "gone"]


def test_a_project_tcw_4_will_not_ask_for_is_not_named_as_still_3x(tcw, tmp_path):  # noqa: F811
    """`deep` is above an upstream project of a child: no command in `app`
    reads it."""
    build(tmp_path, {
        "app": "id: app\nprojects:\n  children:\n    kid: ../kid\n",
        "kid": passing("kid", "lib").replace("projects:\n", "projects:\n  parent:\n    app: ../app\n"),
        "lib": passing("lib", "deep"), "deep": passing("deep", "deeper"), "deeper": passing("deeper")})
    said = migrate(tcw, tmp_path / "app").err
    assert "'lib' is still" in said and "'deep' is still" not in said and "'deeper' is still" not in said


def test_a_loop_of_projects_above_stops_the_run(tcw, tmp_path):  # noqa: F811
    """TCW 4 refuses the loop in every project below it."""
    build(tmp_path, {"app": passing("app", "under"), "under": passing("under", "wide"),
                     "wide": passing("wide", "deep"), "deep": passing("deep", "wide")})
    said = migrate(tcw, tmp_path / "app", 3).err
    assert "B4" in said and "parent, upstream or extends entries that make the loop" in said


def test_a_related_project_s_order_is_decided_by_what_its_own_run_sees(tcw, tmp_path):  # noqa: F811
    """TCW-210: `low` lists `mid` before `top`, which `mid` inherits from, and
    so its own run puts `top` first. That changes the order of `kid`, which
    `low` cannot see, so a run in `app` must predict the same."""
    build(tmp_path, {
        "one": passing("one"), "top": passing("top"), "mid": passing("mid", "one", "top"),
        "low": passing("low", "mid", "top"),
        "app": passing("app", "low").replace("projects:\n", "projects:\n  children:\n    kid: ../kid\n"),
        "kid": passing("kid", "top", "low").replace("projects:\n", "projects:\n  parent:\n    app: ../app\n")})
    assert "load order" not in migrate(tcw, tmp_path / "app").err
    for name in ("one", "top", "mid", "low"):
        migrate(tcw, tmp_path / name)
    assert parents_of(tmp_path, "low") == ["top", "mid"]
    checked = tcw(["validate"], tmp_path / "app")
    assert "load order" not in checked.out + checked.err, checked


def test_what_an_upstream_project_extends_through_its_parent_is_followed(tcw, tmp_path):  # noqa: F811
    """`under` extends `lib`, which only its parent `hub` places, and `lib`
    has `low` as an upstream: so `under` inherits from `low`."""
    build(tmp_path, {
        "app": passing("app", "under", "low"), "lib": passing("lib", "low"), "low": passing("low"),
        "under": "id: under\nprojects:\n  parent:\n    hub: ../hub\ncapabilities:\n  extends: [lib]\n",
        "hub": "id: hub\nprojects:\n  children:\n    under: ../under\n  upstream:\n    lib: ../lib\n"})
    migrate(tcw, tmp_path / "app")
    assert parents_of(tmp_path, "app") == ["low", "under"]
    for name in ("low", "lib", "hub", "under"):
        migrate(tcw, tmp_path / name)
    checked = tcw(["validate"], tmp_path / "app")
    assert "0 errors, 0 warnings, 0 unresolved" in checked.out + checked.err, checked


@pytest.mark.parametrize("steps", [1, 2])
def test_a_term_folder_with_the_id_of_a_plain_parent_is_the_project_s_own(tcw, tmp_path, steps):  # noqa: F811
    """TCW 3 read nothing of `billing`, so `billing/till` is `app`'s term and
    not the term `till` of that project."""
    last = "under" if steps == 1 else "wide"
    family = {
        "app": "id: app\nprojects:\n  upstream:\n    under: ../under\ntaxonomy:\n  extends: [under]\n",
        "under": f"id: under\nprojects:\n  parent:\n    {'billing' if steps == 1 else 'wide'}: "
                 f"../{'billing' if steps == 1 else 'wide'}\n",
        "billing": f"id: billing\nprojects:\n  children:\n    {last}: ../{last}\n"}
    if steps == 2:
        family["wide"] = ("id: wide\nprojects:\n  parent:\n    billing: ../billing\n"
                          "  children:\n    under: ../under\n")
    build(tmp_path, family, {"app/shop": "relatesTo: [billing/till]\n", "app/billing": "",
                             "billing/till": ""})
    own = tmp_path / "app/docs/taxonomy/billing/till"
    own.mkdir()
    (own / "meta.yaml").write_text("name: own\nkind: Vocabulary\n")
    (own / "description.md").write_text("x\n")
    for name in ("billing", *(["wide"] if steps == 2 else []), "under", "app"):
        migrate(tcw, tmp_path / name)
    assert relates_to(tmp_path) == ["app.taxonomy/billing/till"]


def test_what_is_not_sure_of_the_taxonomy_says_nothing_of_the_capabilities(tcw, tmp_path):  # noqa: F811
    """`app` extends the capabilities of `wide` itself, so TCW 3 read both
    and refused the reference."""
    build(tmp_path, {
        "app": "id: app\nprojects:\n  upstream:\n    under: ../under\n    wide: ../wide\n    hub: ../hub\n"
               "taxonomy:\n  extends: [under]\ncapabilities:\n  extends: [wide, hub]\n",
        "under": "id: under\nprojects:\n  parent:\n    wide: ../wide\n",
        "wide": "id: wide\nprojects:\n  children:\n    under: ../under\n", "hub": "id: hub\n"})
    for at, more in (("app/docs/capabilities/cli/x", "Blocked by: auth/login\n"),
                     ("wide/docs/capabilities/auth/login", ""), ("hub/docs/capabilities/auth/login", "")):
        (tmp_path / at).mkdir(parents=True)
        (tmp_path / at / "meta.yaml").write_text(f"name: X\nStatus: Supported\n{more}")
        (tmp_path / at / "description.md").write_text("x\n")
    for name in ("wide", "under", "hub"):
        migrate(tcw, tmp_path / name)
    said = migrate(tcw, tmp_path / "app", 3).err
    assert "B10" in said and "(hub, wide)" in said


def test_a_project_missing_far_above_does_not_stop_the_run_for_an_entry_elsewhere(tcw, tmp_path):  # noqa: F811
    """`gone` is in `app`'s load order only through `wide`, far above. That
    `kid` names it too changes nothing."""
    build(tmp_path, {
        "app": "id: app\nprojects:\n  upstream:\n    under: ../under\n  children:\n    kid: ../kid\n"
               "capabilities:\n  extends: [peer]\n",
        "kid": "id: kid\nprojects:\n  parent:\n    app: ../app\n  upstream:\n    peer: ../peer\n    gone: ../gone\n",
        "peer": "id: peer\n", "under": "id: under\nprojects:\n  upstream:\n    wide: ../wide\n",
        "wide": "id: wide\nprojects:\n  upstream:\n    gone: ../gone\n"})
    migrate(tcw, tmp_path / "app")
    assert parents_of(tmp_path, "app") == ["under", "peer"]


@pytest.mark.parametrize("migrated", [(), ("deep", "wide", "under")], ids=["3.x", "on TCW 4"])
def test_a_project_far_above_is_not_one_that_extends_may_name(tcw, tmp_path, migrated):  # noqa: F811
    """`wide` passes nothing of `deep` on, so `app` would not inherit it."""
    build(tmp_path, {
        "app": passing("app", "under").replace("extends: [under]", "extends: [under, deep]"),
        "under": passing("under", "wide"), "deep": passing("deep"),
        "wide": "id: wide\nprojects:\n  upstream:\n    deep: ../deep\n"})
    for name in migrated:
        migrate(tcw, tmp_path / name)
    assert "B14" in migrate(tcw, tmp_path / "app", 3).err


TERMS = "taxonomy:\n  extends: "


@pytest.mark.parametrize("clash", [False, True], ids=["one project", "another has the folder"])
def test_a_child_s_id_does_not_hide_a_term_tcw_3_may_have_read(tcw, tmp_path, clash):  # noqa: F811
    """`kid` is a child of `app` and a term folder of `wide`, which `under`
    extended. No term of the child, or of `hub`, has the path."""
    ups = "  upstream:\n    under: ../under\n    hub: ../hub\n"
    build(tmp_path, {
        "app": f"id: app\nprojects:\n{ups}  children:\n    kid: ../kid\n{TERMS}[under, hub]\n",
        "kid": "id: kid\nprojects:\n  parent:\n    app: ../app\n", "hub": "id: hub\n",
        "under": f"id: under\nprojects:\n  parent:\n    wide: ../wide\n{TERMS}[wide]\n",
        "wide": "id: wide\nprojects:\n  children:\n    under: ../under\n"},
        {"wide/kid": "", "wide/kid/till": "", **({"hub/kid": "", "hub/kid/other": ""} if clash else {})})
    item = tmp_path / "app/docs/work/2026-10-01-a"
    item.mkdir(parents=True)
    (item / "item.yaml").write_text("title: A\nstage: request\npriority: medium\n")
    (item / "capabilities.yaml").write_text("taxonomy:\n  changed:\n  - kid/till\n")
    for name in ("wide", "under", "hub", "app"):
        migrate(tcw, tmp_path / name)
    routed = yaml.safe_load((item / "capabilities.yaml").read_text())
    assert routed["taxonomy"]["changed"] == ["wide.taxonomy/kid/till"]


@pytest.mark.parametrize("folders", [1, 2])
def test_a_reference_with_two_readings_is_for_the_user_to_settle(tcw, tmp_path, folders):  # noqa: F811
    """`wide/till` is the term `till` of `wide`, or a term of a folder `wide`,
    by whether `under` extended `wide`. Two projects with that folder would
    have made TCW 3 refuse it, so then it is the former."""
    hubs = ["hub", "mill"][:folders]
    ups = "".join(f"    {pid}: ../{pid}\n" for pid in ("under", *hubs))
    build(tmp_path, {
        "app": f"id: app\nprojects:\n  upstream:\n{ups}{TERMS}[under, {', '.join(hubs)}]\n",
        "under": f"id: under\nprojects:\n  parent:\n    wide: ../wide\n{TERMS}[wide]\n",
        "wide": "id: wide\nprojects:\n  children:\n    under: ../under\n",
        **{pid: f"id: {pid}\n" for pid in hubs}},
        {"app/shop": "relatesTo: [wide/till]\n", "wide/till": "",
         **{f"{pid}/{path}": "" for pid in hubs for path in ("wide", "wide/till")}})
    (tmp_path / "app/docs/taxonomy/shop/description.md").write_text("See [t](tcw://T/wide/till).\n")
    for name in ("wide", "under", *hubs):
        migrate(tcw, tmp_path / name)
    said = migrate(tcw, tmp_path / "app", 3 if folders == 1 else 0)
    if folders == 1:
        assert said.err.count("can be till of 'wide' or wide/till of 'hub'") == 2, said
    else:
        assert relates_to(tmp_path) == ["wide.taxonomy/till"]


@pytest.mark.parametrize("gone", [True, False], ids=["a missing folder", "the right folder"])
def test_a_project_above_a_child_s_upstream_is_not_one_app_will_find(tcw, tmp_path, gone):  # noqa: F811
    """`hub` places `deep` at a missing folder. The upstream of `app`'s child
    places it rightly, but TCW 4 does not look there when it reads `app`."""
    where = "../gone/deep" if gone else "../deep"
    build(tmp_path, {
        "app": "id: app\nprojects:\n  parent:\n    hub: ../hub\n  children:\n    kid: ../kid\n"
               "capabilities:\n  extends: [peer]\n",
        "hub": f"id: hub\nprojects:\n  parent:\n    deep: {where}\n  children:\n    app: ../app\n"
               "  upstream:\n    peer: ../peer\n",
        "kid": "id: kid\nprojects:\n  parent:\n    app: ../app\n  upstream:\n    mill: ../mill\n",
        "mill": "id: mill\nprojects:\n  upstream:\n    deep: ../deep\n",
        "deep": "id: deep\nprojects:\n  children:\n    hub: ../hub\n  upstream:\n    peer: ../peer\n"
                "capabilities:\n  extends: [peer]\n",
        "peer": "id: peer\n"})
    said = migrate(tcw, tmp_path / "app", 3 if gone else 0)
    assert ("B5" in said.err and "'deep' is not on this machine" in said.err) is gone


def test_a_project_at_a_missing_folder_is_not_read_from_elsewhere(tcw, tmp_path):  # noqa: F811
    """`hub` places `deep` at a missing folder. The run read it on the way up
    from `under`, which is on TCW 4; `app` would still look where `hub` says."""
    build(tmp_path, {
        "app": "id: app\nprojects:\n  parent:\n    hub: ../hub\n  upstream:\n    under: ../under\n"
               "capabilities:\n  extends: [deep]\n",
        "hub": "id: hub\nprojects:\n  children:\n    app: ../app\n  upstream:\n    deep: ../gone/deep\n",
        "under": "id: under\nprojects:\n  upstream:\n    wide: ../wide\n",
        "wide": "id: wide\nprojects:\n  upstream:\n    deep: ../deep\n", "deep": "id: deep\n"})
    for name in ("deep", "wide", "under"):
        migrate(tcw, tmp_path / name)
    assert "'deep' is not on this machine" in migrate(tcw, tmp_path / "app", 3).err


def test_a_reorder_is_held_back_by_what_is_above_a_child_s_upstream(tcw, tmp_path):  # noqa: F811
    """Listing `three` before `hub` would give `app` a load order without a
    conflict, and change the one of its child `kid`. That shows only with
    `mid`, which is above `far`, an upstream of `kid`."""
    build(tmp_path, {
        "app": "id: app\nprojects:\n  upstream:\n    three: ../three\n  parent:\n    hub: ../hub\n"
               "  children:\n    kid: ../kid\ncapabilities:\n  extends: [three]\n",
        "hub": "id: hub\nprojects:\n  children:\n    app: ../app\n  upstream:\n    two: ../two\n"
               "    four: ../four\n    three: ../three\ncapabilities:\n  extends: [three]\n",
        "kid": "id: kid\nprojects:\n  upstream:\n    far: ../far\n  parent:\n    app: ../app\n"
               "capabilities:\n  extends: [far]\n",
        "far": passing("far", "mid"), "mid": passing("mid", "four", "two"),
        "two": passing("two", "four", "three"), "three": passing("three", "four"), "four": passing("four")})
    assert "load order" in migrate(tcw, tmp_path / "app").err
    assert parents_of(tmp_path, "app") == ["hub", "three"]


@pytest.mark.parametrize("ups", [("one", "under"), ("under", "one")], ids=["missing first", "missing last"])
def test_a_project_that_a_child_names_too_is_still_followed_up(tcw, tmp_path, ups):  # noqa: F811
    """`one` places `deep` at a missing folder, so the run asks for it before
    it has read `under`. `mid`, which places it rightly, is placed through
    `kid` by then."""
    links = "".join(f"    {pid}: ../{pid}\n" for pid in ups)
    build(tmp_path, {
        "app": f"id: app\nprojects:\n  upstream:\n{links}  children:\n    kid: ../kid\n{TERMS}[under]\n",
        "kid": "id: kid\nprojects:\n  parent:\n    app: ../app\n  upstream:\n    mid: ../mid\n",
        "one": "id: one\nprojects:\n  upstream:\n    deep: ../gone/deep\n",
        "under": f"id: under\nprojects:\n  upstream:\n    mid: ../mid\n{TERMS}[mid]\n",
        "mid": f"id: mid\nprojects:\n  upstream:\n    deep: ../deep\n{TERMS}[deep]\n",
        "deep": "id: deep\n"}, {**SHOP, "deep/till": ""})
    migrate(tcw, tmp_path / "app")
    assert relates_to(tmp_path) == ["deep.taxonomy/till"]


def test_two_readings_neither_of_them_sure_are_for_the_user_too(tcw, tmp_path):  # noqa: F811
    """As above, where `mid`, which has the folder `wide`, is itself a
    project that TCW 3 may not have read."""
    build(tmp_path, {
        "app": f"id: app\nprojects:\n  upstream:\n    under: ../under\n{TERMS}[under]\n",
        "under": f"id: under\nprojects:\n  parent:\n    mid: ../mid\n{TERMS}[mid]\n",
        "mid": "id: mid\nprojects:\n  parent:\n    wide: ../wide\n  children:\n    under: ../under\n",
        "wide": "id: wide\nprojects:\n  children:\n    mid: ../mid\n"},
        {"app/shop": "relatesTo: [wide/till]\n", "wide/till": "", "mid/wide": "", "mid/wide/till": ""})
    for name in ("wide", "mid", "under"):
        migrate(tcw, tmp_path / name)
    assert "can be till of 'wide' or wide/till of 'mid'" in migrate(tcw, tmp_path / "app", 3).err


@pytest.mark.parametrize("link", [False, True], ids=["relatesTo", "link"])
def test_a_reference_written_in_full_by_hand_gets_the_manifest_entry_too(tcw, tmp_path, link):  # noqa: F811
    """A run that stops at a reference with two readings asks for the full
    identifier. `wide` is not beside `app`, so TCW 4 would not find it."""
    build(tmp_path, {
        "app": f"id: app\nprojects:\n  upstream:\n    under: ../libs/under\n{TERMS}[under]\n",
        "libs/under": f"id: under\nprojects:\n  parent:\n    wide: ../wide\n{TERMS}[wide]\n",
        "libs/wide": "id: wide\nprojects:\n  children:\n    under: ../under\n"},
        {"app/shop": "" if link else "relatesTo: [wide.taxonomy/till]\n", "libs/wide/till": ""})
    if link:
        (tmp_path / "app/docs/taxonomy/shop/description.md").write_text(
            "See [t](tcw://wide.taxonomy/till).\n")
    for name in ("libs/wide", "libs/under", "app"):
        migrate(tcw, tmp_path / name)
    assert "0 errors, 0 warnings, 0 unresolved" in tcw(["validate"], tmp_path / "app").err
