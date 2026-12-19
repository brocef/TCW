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
