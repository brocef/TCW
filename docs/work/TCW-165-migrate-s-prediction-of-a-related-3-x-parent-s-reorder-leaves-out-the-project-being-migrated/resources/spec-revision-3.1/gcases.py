"""The s4 runs that the chosen design or the alternative withheld anything in, as e2e cases."""
import json
from pathlib import Path
R3 = Path("/private/tmp/claude-501/s/918814557299/scratchpad/r3"); HERE = Path(__file__).resolve().parent
rel = {"p": "ws", "c0": "ws/c0", "c1": "ws/c1", "gc": "ws/c0/gc"}
def r(t): return rel.get(t, "far/" + t)
def key(o): return (0, -int(o[1:])) if o.startswith("n") else (1, ["p", "c0", "c1", "gc"].index(o))
L = json.load(open(R3 / "families-g3.json")); jobs = json.load(open(R3 / "dg3.jobs.json"))
A = json.load(open(HERE / "dg3-alt.res.json")); C = json.load(open(R3 / "dg3-chosen.res.json"))
cases = []
for job, a, c in zip(jobs, A, C):
    if max(a["rechecks"], c["rechecks"]) < 2: continue
    path = Path(job[-1]).relative_to(R3 / "famg3"); seed = path.parts[0]; first = str(Path(*path.parts[1:]))
    t = next(t for t in L[seed]["targets"] if r(t) == first)
    rest = sorted([o for o in L[seed]["targets"] if o != t], key=key)
    cases.append({"name": f"dg3/{seed}-{t}", "base": str(R3 / "famg3" / seed), "first": first,
                  "rest": [r(o) for o in rest], "validate": first})
json.dump(cases, open(HERE / "g-cases.json", "w")); print(len(cases))
