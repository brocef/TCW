"""against31.py OLD NEW: compares this round's end-to-end outputs (NEW: this
folder's all-{main,new}-*.json and withheld-*.json) with spec revision 3.1's
(OLD: its all-{main,C}-*.json and spec revision 3's withheld-*.json, which
must be copied into OLD), pair by pair: which pairs changed their first-run
order, their validate order, or the files after the first or the last run."""
import json, sys
old, new = sys.argv[1:3]
ok = lambda g: g["first"] == g["validate"]
def load(d, v): return {g["name"]: g for i in range(4) for g in json.load(open(f"{d}/all-{v}-{i}.json"))}
for label, a, b in (("main", load(old, "main"), load(new, "main")),
                    ("new code against the chosen design as measured", load(old, "C"), load(new, "new"))):
    ch = [k for k in a if (a[k]["first"], a[k]["validate"]) != (b[k]["first"], b[k]["validate"])]
    print(f"{label}: agree before {sum(map(ok, a.values()))}, now {sum(map(ok, b.values()))}; "
          f"pairs whose orders changed {len(ch)}")
    for k in ch:
        print(f"   {k}: first {a[k]['first']} -> {b[k]['first']}; validate {a[k]['validate']} -> "
              f"{b[k]['validate']}; agrees {ok(a[k])} -> {ok(b[k])}")
    fd = [k for k in a if a[k]["dfirst"] != b[k]["dfirst"]]
    ld = sorted(k for k in a if a[k]["dlast"] != b[k]["dlast"])
    print(f"   files after the first run changed: {len(fd)}; after the last run: {len(ld)}")
    print(f"   rounds of the first run changed: {sum(1 for k in a if a[k]['rounds'] != b[k]['rounds'])}")
for label, fa, fb in (("withheld, main", "withheld-main.json", "withheld-main.json"),
                      ("withheld, new code against the chosen design", "withheld-chosen.json",
                       "withheld-new.json")):
    a = {g["name"]: g for g in json.load(open(f"{old}/{fa}"))}
    b = {g["name"]: g for g in json.load(open(f"{new}/{fb}"))}
    assert set(a) == set(b)
    ch = [k for k in a if (a[k]["first"], a[k]["validate"]) != (b[k]["first"], b[k]["validate"])]
    print(f"{label}: agree before {sum(map(ok, a.values()))}, now {sum(map(ok, b.values()))}; changed {ch}")
    for k in ch:
        print(f"   {k}: first {a[k]['first']} -> {b[k]['first']}; validate {a[k]['validate']} -> {b[k]['validate']}")
