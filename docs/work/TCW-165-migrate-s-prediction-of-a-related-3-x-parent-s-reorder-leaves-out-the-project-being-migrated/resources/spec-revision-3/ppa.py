import sys, os; sys.path.insert(0, sys.argv[1])
from pathlib import Path
from tcw.migrate import plan as P, family as Fm
seen = {}
orig = Fm.read_family
def rf(*a, **k):
    f = orig(*a, **k); seen.setdefault("f", f); return f
Fm.read_family = rf
if os.environ.get("PATCH"): exec(open(os.environ["PATCH"]).read())
P.make_plan(Path(sys.argv[2]), no_jira=True)
f = seen["f"]; print({k: [l.id for l in v] for k, v in f.predicted.items()}, "active", f.active.id, "in predicted:", f.active.id in f.predicted)
