"""usage: withheld.py -- after dry.py has run on famg3 and fams4: every run the
chosen design settled in more than one round (it withheld something), run end
to end with main's code and with the chosen design; report pairs where main
agrees and the chosen design does not."""
import json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
PY = sys.executable
W = "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165"
rel = {"p": "ws", "c0": "ws/c0", "c1": "ws/c1", "gc": "ws/c0/gc"}
def r(t): return rel.get(t, "far/" + t)
def key(o): return (0, -int(o[1:])) if o.startswith("n") else (1, ["p", "c0", "c1", "gc"].index(o))
cases = []
for name, fam, lists in (("dg3", "famg3", "families-g3.json"), ("ds4", "fams4", "families-s4.json")):
    L = json.load(open(HERE / lists))
    jobs = json.load(open(HERE / f"{name}.jobs.json"))
    res = json.load(open(HERE / f"{name}-chosen.res.json"))
    for job, got in zip(jobs, res):
        if got["rechecks"] < 2:
            continue
        path = Path(job[-1]).relative_to(HERE / fam)
        seed = path.parts[0]; first = str(Path(*path.parts[1:]))
        t = next(t for t in L[seed]["targets"] if r(t) == first)
        rest = sorted([o for o in L[seed]["targets"] if o != t], key=key)
        cases.append({"name": f"{name}/{seed}-{t}", "base": str(HERE / fam / seed),
                      "first": first, "rest": [r(o) for o in rest], "validate": first})
json.dump(cases, open(HERE / "withheld-cases.json", "w"))
print("withholding pairs", len(cases))
subprocess.run([PY, str(HERE / "e2e.py"), str(HERE / "maintree"), str(HERE / "withheld-cases.json"), str(HERE / "withheld-main.json")], check=True)
subprocess.run([PY, str(HERE / "e2e.py"), W, str(HERE / "withheld-cases.json"), str(HERE / "withheld-chosen.json"), str(HERE / "patchE.py")],
               check=True, env=dict(os.environ, FIX5="1", E3D="1", ANC="own"))
m = json.load(open(HERE / "withheld-main.json")); c = json.load(open(HERE / "withheld-chosen.json"))
ok = lambda g: g["first"] == g["validate"]
print("main agrees", sum(map(ok, m)), "chosen agrees", sum(map(ok, c)), "of", len(c))
for a, b in zip(m, c):
    if ok(a) and not ok(b): print("  REGRESSION", b)
    elif ok(a) != ok(b): print("  differs", a["name"], "main", ok(a), "chosen", ok(b), b["first"], "|", b["validate"])
