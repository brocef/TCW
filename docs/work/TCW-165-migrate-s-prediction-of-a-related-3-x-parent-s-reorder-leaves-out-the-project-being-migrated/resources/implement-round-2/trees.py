"""trees.py [SHARDS...]: over the 2,522 pairs, the new code against main:
agreement with validate; and, for pairs whose first run withdrew nothing,
whether the files after the first run equal main's, and, for pairs where no
run of the sequence withdrew anything, whether the files after the last run
do (criterion 10.4)."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sh = sys.argv[1:] or ["0", "1", "2", "3"]
L = lambda v: [g for s in sh for g in json.load(open(HERE / f"all-{v}-{s}.json"))]
M, N = L("main"), L("new")
assert [m["name"] for m in M] == [n["name"] for n in N]
ok = lambda g: g["first"] == g["validate"]
print("pairs", len(M), "agree: main", sum(map(ok, M)), "new", sum(map(ok, N)))
print("main agrees, new not:", [n["name"] for m, n in zip(M, N) if ok(m) and not ok(n)])
print("new agrees, main not:", len([n for m, n in zip(M, N) if ok(n) and not ok(m)]))
rounds = {}
for n in N: rounds[n["rounds"]] = rounds.get(n["rounds"], 0) + 1
print("rounds of the first run (new):", dict(sorted(rounds.items())),
      "most rounds of a later run:", max(n["restrounds"] for n in N))
print("first-run failures: main", sum(1 for m in M if m["firstcode"] != 0),
      "new", sum(1 for n in N if n["firstcode"] != 0),
      "; later-run failures: main", sum(m["restfail"] for m in M), "new", sum(n["restfail"] for n in N))
f1 = [(m, n) for m, n in zip(M, N) if n["rounds"] <= 1]
d1 = [n["name"] for m, n in f1 if m["dfirst"] != n["dfirst"]]
fl = [(m, n) for m, n in zip(M, N) if n["rounds"] <= 1 and n["restrounds"] <= 1]
dl = [n["name"] for m, n in fl if m["dlast"] != n["dlast"]]
f1l = [n["name"] for m, n in f1 if m["dlast"] != n["dlast"]]
fw = [(m, n) for m, n in zip(M, N) if n["rounds"] >= 2]
dw = [n["name"] for m, n in fw if m["dfirst"] != n["dfirst"]]
print(f"first run withdrew nothing {len(f1)}, files after it differ from main {len(d1)} {d1[:10]}")
print(f"  of those, files after the last run differ {len(f1l)} {f1l[:10]}")
print(f"no run of the sequence withdrew anything {len(fl)}, final files differ {len(dl)} {dl[:10]}")
print(f"first run withdrew {len(fw)}, files after it differ from main {len(dw)}")
