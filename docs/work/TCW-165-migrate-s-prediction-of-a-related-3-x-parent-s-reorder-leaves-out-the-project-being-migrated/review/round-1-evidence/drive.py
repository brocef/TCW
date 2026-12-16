import json, subprocess, sys, shutil, re
from pathlib import Path
F = Path("/private/tmp/claude-501/s/918814557299/scratchpad/fuzz165")
PY = "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165/.venv/bin/python"
NEW = "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165"
OLD = "/private/tmp/claude-501/s/918814557299/scratchpad/tcw165-onmain"
N = int(sys.argv[1])
fam = F / "fam"; shutil.rmtree(fam, ignore_errors=True); fam.mkdir()
def runner(tree, jobs, name):
    (F / f"{name}.jobs").write_text(json.dumps(jobs))
    subprocess.run([PY, "-I", str(F / "run.py"), tree, str(F / f"{name}.jobs"), str(F / f"{name}.res")], check=True)
    return json.loads((F / f"{name}.res").read_text())
specs = {}
for s in range(N):
    d = fam / str(s)
    specs[s] = json.loads(subprocess.check_output([PY, "-I", str(F / "gen.py"), str(s), str(d)]))
pre = [["migrate", "--no-jira", p] for s in specs for p in specs[s]["premigrate"]]
r = runner(NEW, pre, "pre")
bad = {s for s in specs for p in specs[s]["premigrate"] for job, res in zip(pre, r) if job[-1] == p and res["code"] != 0}
print("premigrate failures in seeds:", sorted(bad))
jobs, keys = [], []
for s in specs:
    if s in bad: continue
    for t, d in specs[s]["targets"].items():
        jobs.append(["migrate", "--no-jira", "--dry-run", d]); keys.append((s, t))
old = runner(OLD, jobs, "old"); new = runner(NEW, jobs, "new")
same = diff = 0; dist = {}
diffs = []
for k, o, n in zip(keys, old, new):
    dist[n["rechecks"]] = dist.get(n["rechecks"], 0) + 1
    so = o["err"].replace(str(fam), "X"); sn = n["err"].replace(str(fam), "X")
    if (o["code"], o["out"], so) == (n["code"], n["out"], sn):
        same += 1
    else:
        diff += 1; diffs.append((k, n["rechecks"], o["code"], n["code"]))
    if isinstance(n["code"], str) or isinstance(o["code"], str):
        print("EXCEPTION", k, o["code"], n["code"])
print("targets", len(keys), "same", same, "different", diff)
print("rounds distribution (new):", dist)
for x in diffs: print("DIFF", x)
json.dump({"keys": keys, "specs": specs, "bad": sorted(bad)}, open(F / "state.json", "w"))
