"""usage: dry2.py NAME -- dry-runs the jobs of r3/NAME.jobs.json with the worktree
and patchF.py (environment as given), and compares with r3/NAME-main.res.json:
rounds, and whether every run settled in one round prints byte for byte what
main prints (Goal 3)."""
import json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
R3 = Path("/private/tmp/claude-501/s/918814557299/scratchpad/r3")
W = "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165"
name, tag = sys.argv[1], sys.argv[2]
jp = R3 / f"{name}.jobs.json"; jobs = json.load(open(jp))
out = HERE / f"{name}-{tag}.res.json"
e = dict(os.environ, PATCH=str(HERE / "patchF.py"))
subprocess.run([sys.executable, "-I", str(HERE / "run2.py"), W, str(jp), str(out)], check=True, env=e)
got, main = json.load(open(out)), json.load(open(R3 / f"{name}-main.res.json"))
dist, same, diff = {}, 0, []
for j, a, b in zip(jobs, got, main):
    dist[a["rechecks"]] = dist.get(a["rechecks"], 0) + 1
    if a["rechecks"] <= 1:
        if (a["out"], a["err"], a["code"]) == (b["out"], b["err"], b["code"]): same += 1
        else: diff.append(j[-1])
print(f"{name} {tag}: runs {len(jobs)} rounds {dict(sorted(dist.items()))} one-round identical to main {same} differ {len(diff)}")
for d in diff[:10]: print("   DIFF", d)
