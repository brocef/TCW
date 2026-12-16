import sys, tempfile, yaml
from pathlib import Path
sys.path.insert(0, "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-166")
from tests.migrate.test_migrate_family_lookup import proj4, proj3, family_of, tcw4_answer
from tests.projectfiles import write_manifest

def layout(tmp):
    ws = tmp / "ws"
    m = proj4(ws / "m", "m", parents=["p", "x"], children=[])
    proj4(ws / "p", "p", parents=["g"], children=[])
    g = proj4(ws / "g", "g", parents=[], children=[])
    write_manifest(g, {"x": "../../far/x"})
    far = proj4(tmp / "far/x", "x", parents=[], children=[])
    a = proj3(ws / "a", "id: a\nprojects:\n  parent:\n    m: ../m\n    p: ../p\n", git=False)
    return a, m, far

for early in (False, True):
    tmp = Path(tempfile.mkdtemp(dir="/private/tmp/claude-501/s/918814557299/scratchpad/r166"))
    a, m, far = layout(tmp)
    print("TCW4 from m:", tcw4_answer(m, "x", m))
    fam = family_of(a)
    if early:
        fam.quiet("p")
    x = fam.member("x", "t", "f")
    print("early quiet(p)" if early else "plain", "->", x and x.folder, [b.code for b in fam.blockers])
    print("  blocker:", [b.why if hasattr(b,'why') else b for b in fam.blockers][:1])
