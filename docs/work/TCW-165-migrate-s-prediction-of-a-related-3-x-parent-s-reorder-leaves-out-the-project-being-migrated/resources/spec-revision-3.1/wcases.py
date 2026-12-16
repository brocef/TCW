"""The s4 runs that the chosen design or the alternative withheld anything in, as e2e cases."""
import json
from pathlib import Path
R3 = Path("/private/tmp/claude-501/s/918814557299/scratchpad/r3"); HERE = Path(__file__).resolve().parent
rel = {"p": "ws", "c0": "ws/c0", "c1": "ws/c1", "gc": "ws/c0/gc"}
def r(t): return rel.get(t, "far/" + t)
def key(o): return (0, -int(o[1:])) if o.startswith("n") else (1, ["p", "c0", "c1", "gc"].index(o))
L = json.load(open(R3 / "families-s4.json")); jobs = json.load(open(R3 / "ds4.jobs.json"))
A = json.load(open(HERE / "ds4-alt.res.json")); C = json.load(open(R3 / "ds4-chosen.res.json"))
cases = []
for job, a, c in zip(jobs, A, C):
    if max(a["rechecks"], c["rechecks"]) < 2: continue
    path = Path(job[-1]).relative_to(R3 / "fams4"); seed = path.parts[0]; first = str(Path(*path.parts[1:]))
    t = next(t for t in L[seed]["targets"] if r(t) == first)
    rest = sorted([o for o in L[seed]["targets"] if o != t], key=key)
    cases.append({"name": f"ds4/{seed}-{t}", "base": str(R3 / "fams4" / seed), "first": first,
                  "rest": [r(o) for o in rest], "validate": first})
json.dump(cases, open(HERE / "w-cases.json", "w")); print(len(cases))
