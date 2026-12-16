"""usage: cases.py FAMDIR LISTS.json N -- writes all-cases-0..N-1.json: every
(seed, 3.x project) pair of the set, the rest of its family migrated parents
first (far projects highest number first, then ws, ws/c0, ws/c1, ws/c0/gc),
split into N shards for runall.sh."""
import json, sys
fam, lists, n = sys.argv[1], json.load(open(sys.argv[2])), int(sys.argv[3])
rel = {"p": "ws", "c0": "ws/c0", "c1": "ws/c1", "gc": "ws/c0/gc"}
def r(t): return rel.get(t, "far/" + t)
def key(o): return (0, -int(o[1:])) if o.startswith("n") else (1, ["p", "c0", "c1", "gc"].index(o))
cases = []
for s, v in lists.items():
    for t in v["targets"]:
        rest = sorted([o for o in v["targets"] if o != t], key=key)
        cases.append({"name": f"{s}-{t}", "base": f"{fam}/{s}", "first": r(t),
                      "rest": [r(o) for o in rest], "validate": r(t)})
for i in range(n):
    json.dump(cases[i::n], open(f"all-cases-{i}.json", "w"))
print(len(cases))
