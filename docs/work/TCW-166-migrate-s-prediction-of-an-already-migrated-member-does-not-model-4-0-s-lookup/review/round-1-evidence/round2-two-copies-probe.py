import sys, tempfile
from pathlib import Path
sys.path.insert(0, "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-166")
from tests.migrate.test_migrate_family_lookup import proj4, proj3, family_of, tcw4_answer
from tests.projectfiles import write_manifest
B = Path("/private/tmp/claude-501/s/918814557299/scratchpad/r166b")
t = Path(tempfile.mkdtemp(dir=B)); ws = t / "ws"
m = proj4(ws/"m", "m", parents=["p", "x"], children=[]); write_manifest(m, {"p": "../p"})
proj4(ws/"p", "p", parents=["g"], children=[])
proj4(t/"other/p", "p", parents=[], children=[])
g = proj4(ws/"g", "g", parents=[], children=[]); write_manifest(g, {"x": "../../far/x"})
proj4(t/"far/x", "x", parents=[], children=[])
a = proj3(ws/"a", "id: a\nprojects:\n  parent:\n    p: ../../other/p\n    m: ../m\n", git=False)
print("TCW4:", tcw4_answer(m, "x", m))
fam = family_of(a)
x = fam.member("x", "t", "f")
print("p listed first, no early read:", x and x.folder, [b.code for b in fam.blockers])
