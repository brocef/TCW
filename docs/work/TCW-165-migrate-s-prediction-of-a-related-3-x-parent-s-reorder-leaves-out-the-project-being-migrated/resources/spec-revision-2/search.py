"""usage: search.py NAME N OFF THREE [PATCH] -- dry-run every 3.x project of N random families; rounds per run."""
import json, subprocess, sys, shutil, os
from pathlib import Path
X = Path("/private/tmp/claude-501/s/918814557299/scratchpad/spec165")
G = Path("/private/tmp/claude-501/s/918814557299/scratchpad/fuzz165/gen.py")
PY = "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165/.venv/bin/python"
TREE = "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165"
name, n, off, three = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
patch = sys.argv[5] if len(sys.argv) > 5 else ""
fam = X / f"fam-{name}"; shutil.rmtree(fam, ignore_errors=True); fam.mkdir()
env = dict(os.environ, OFF=off, THREE=three); env.pop("PATCH", None)
specs = {s: json.loads(subprocess.check_output([PY, "-I", str(G), str(s), str(fam / str(s))], env=env)) for s in range(n)}
def run(jobs, tag, p=""):
    e = dict(env); 
    if p: e["PATCH"] = p
    (X / f"{name}-{tag}.jobs").write_text(json.dumps(jobs))
    subprocess.run([PY, "-I", str(X / "run.py"), TREE, str(X / f"{name}-{tag}.jobs"), str(X / f"{name}-{tag}.res")], check=True, env=e)
    return json.loads((X / f"{name}-{tag}.res").read_text())
pre = [["migrate", "--no-jira", p] for s in specs for p in specs[s]["premigrate"]]
run(pre, "pre")
jobs, keys = [], []
for s in specs:
    for t, d in specs[s]["targets"].items():
        jobs.append(["migrate", "--no-jira", "--dry-run", d]); keys.append((s, t))
res = run(jobs, "dry", patch)
dist = {}
for k, r in zip(keys, res):
    dist[r["rechecks"]] = dist.get(r["rechecks"], 0) + 1
    if r["rechecks"] >= 3 or isinstance(r["code"], str):
        print("NOTE", k, r["rechecks"], r["code"])
print(name, "runs", len(keys), "rounds distribution", dict(sorted(dist.items())))
json.dump({"specs": {str(k): v for k, v in specs.items()}}, open(X / f"{name}-state.json", "w"))
