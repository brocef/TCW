"""trees.py SHARDS...: over the 2,522 pairs, C (chosen, seeds from original) and alt against main:
agreement with validate; and, for pairs whose first run withdrew nothing, whether the files after the first run equal main's;
for pairs where no run of the sequence withdrew anything, whether the files after the last run equal main's."""
import json, sys
sh = sys.argv[1:] or ["0", "1", "2", "3"]
L = lambda v: [g for s in sh for g in json.load(open(f"all-{v}-{s}.json"))]
M, C, A = L("main"), L("C"), L("alt")
ok = lambda g: g["first"] == g["validate"]
print("pairs", len(M), "agree: main", sum(map(ok, M)), "C", sum(map(ok, C)), "alt", sum(map(ok, A)))
print("main agrees, C not:", [c["name"] for m, c in zip(M, C) if ok(m) and not ok(c)])
print("main agrees, alt not:", [a["name"] for m, a in zip(M, A) if ok(m) and not ok(a)])
print("C and alt differ in agreement:", [a["name"] for c, a in zip(C, A) if ok(c) != ok(a)])
print("C and alt differ in first order:", [a["name"] for c, a in zip(C, A) if c["first"] != a["first"]])
for name, V in (("C", C), ("alt", A)):
    f1 = [(m, v) for m, v in zip(M, V) if v["rounds"] <= 1]
    d1 = [v["name"] for m, v in f1 if m["dfirst"] != v["dfirst"]]
    fl = [(m, v) for m, v in zip(M, V) if v["rounds"] <= 1 and v["restrounds"] <= 1]
    dl = [v["name"] for m, v in fl if m["dlast"] != v["dlast"]]
    fw = [(m, v) for m, v in zip(M, V) if v["rounds"] >= 2]
    dw = [v["name"] for m, v in fw if m["dfirst"] != v["dfirst"]]
    print(f"{name}: first run withdrew nothing {len(f1)}, files after it differ from main {len(d1)} {d1[:5]}; "
          f"no run withdrew anything {len(fl)}, final files differ {len(dl)} {dl[:5]}; "
          f"first run withdrew {len(fw)}, files after it differ {len(dw)}")
