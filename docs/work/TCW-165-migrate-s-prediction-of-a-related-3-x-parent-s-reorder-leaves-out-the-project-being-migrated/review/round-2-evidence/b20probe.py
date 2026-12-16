"""Probe: does keeping the active project's final links in family.predicted
(TCW-165 Design 2) change TCW-166's B20 decision in a run that withdraws
nothing? Run with cwd = a source root (tcw/ and tests/ inside)."""
import sys, tempfile, os
from pathlib import Path
sys.path.insert(0, os.getcwd())
import yaml
import tcw.migrate.config as C
from tests.migrate.test_migrate_config import make
from tests.projectfiles import write_config, write_manifest
from tests.objectcli import tcw as _t  # noqa

def proj4(root, pid, parents=(), children=()):
    d = {"id": pid}
    if parents: d["parents"] = list(parents)
    if children: d["children"] = list(children)
    write_config(root, yaml.safe_dump(d, sort_keys=False)); return root.resolve()

base = Path(tempfile.mkdtemp(prefix="b20probe-")) / "w"; base.mkdir()
x = proj4(base / "x", "x"); write_manifest(x, {"z": "../z1"})
e = proj4(base / "e", "e"); write_manifest(e, {"z": "../z2"})
proj4(base / "z1", "z"); proj4(base / "z2", "z")
ws = base / "ws"
make(ws, {"tcw-config.yaml": "id: a\nprojects:\n  children:\n    s: s\n    m: m\n"
          "  upstream:\n    x: ../x\ncapabilities:\n  extends:\n  - e\n"}, git=True)
make(ws / "s", {"tcw-config.yaml": "id: s\nprojects:\n  parent:\n    a: ..\n"
                "  upstream:\n    e: ../../e\n"}, git=False)
proj4(ws / "m", "m", parents=["a", "z"])
from tcw.migrate.plan import _links, read_project, make_plan
mapping = yaml.safe_load((ws / "tcw-config.yaml").read_text())
links, fam = _links(read_project(ws), mapping)
print("code:", C.__file__, "has recheck:", hasattr(C._Converter, "recheck"))
print("a's parents:", [l.id for l in links.relations.parents])
print("relations blockers:", [b.code for b in links.relations.blockers])
print("family blockers:", [(b.code, b.why[:90]) for b in fam.blockers])
plan = make_plan(ws, no_jira=True)
print("plan blockers:", [b.code for b in plan.blockers])
