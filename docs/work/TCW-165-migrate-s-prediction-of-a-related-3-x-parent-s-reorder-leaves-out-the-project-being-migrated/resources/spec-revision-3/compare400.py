"""Compares runall.sh's output: main against the chosen design, pair by pair,
and against revision 2's design (patchD.py, from revision 2's measurement
when its summary is given). Also sums TRIALSTAT lines."""
import json, sys, glob
from pathlib import Path
H = Path(__file__).resolve().parent
ok = lambda g: g["first"] == g["validate"]
E = {g["name"]: g for i in range(4) for g in json.load(open(H / f"all-E-{i}.json"))}
M = {g["name"]: g for i in range(4) for g in json.load(open(H / f"all-main-{i}.json"))}
print("pairs", len(E), "main agrees", sum(map(ok, M.values())), "chosen agrees", sum(map(ok, E.values())))
print("main agrees, chosen not:", [k for k in E if ok(M[k]) and not ok(E[k])])
print("chosen agrees, main not:", len([k for k in E if ok(E[k]) and not ok(M[k])]))
rounds = {}
for g in E.values(): rounds[g["rounds"]] = rounds.get(g["rounds"], 0) + 1
print("rounds of the first run (chosen):", dict(sorted(rounds.items())))
if len(sys.argv) > 1:
    D = json.load(open(sys.argv[1]))
    print("chosen and patchD differ in agreement on:", [k for k in E if ok(E[k]) != ok(D[k])])
    print("chosen and patchD differ in the first run's order on:", [k for k in E if E[k]["first"] != D[k]["first"]])
lines = [json.loads(l) for f in sorted(glob.glob(str(H / "trial-E-*.jsonl"))) for l in open(f)]
print("re-checks (every migrate of the runs)", len(lines), "with a pair recorded only in a trial", sum(1 for x in lines if x["trial_only"]),
      "with such a pair failing", sum(1 for x in lines if x["trial_only_failing"]), "re-checks withholding", sum(1 for x in lines if x["failed"]))
