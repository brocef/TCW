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
