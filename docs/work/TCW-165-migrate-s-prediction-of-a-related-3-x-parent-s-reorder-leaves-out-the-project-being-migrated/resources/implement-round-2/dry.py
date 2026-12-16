"""usage: dry.py FAMDIR LISTS.json NAME
Dry-runs `tcw migrate --no-jira --dry-run` in every target of every family,
once with main's code (maintree) and once with the new code (newtree, the
source as committed; no patch), and
compares: for every run the variant settled in one round (withheld nothing),
is its output byte for byte main's? Also counts rounds."""
import json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
PY = sys.executable
W = str(HERE / "newtree")
fam, lists, name = Path(sys.argv[1]), json.load(open(sys.argv[2])), sys.argv[3]
rel = {"p": "ws", "c0": "ws/c0", "c1": "ws/c1", "gc": "ws/c0/gc"}
jobs = [["migrate", "--no-jira", "--dry-run", str(fam / s / rel.get(t, "far/" + t))]
        for s, v in lists.items() for t in v["targets"]]
jp = HERE / f"{name}.jobs.json"; jp.write_text(json.dumps(jobs))
def run(tree, out, **env):
    e = dict(os.environ); e.pop("PATCH", None); e.update(env)
    subprocess.run([PY, "-I", str(HERE / "run2.py"), tree, str(jp), str(out)], check=True, env=e)
    return json.load(open(out))
variants = {"new": {}}
main = run(str(HERE / "maintree"), HERE / f"{name}-main.res.json")
for v, extra in variants.items():
    got = run(W, HERE / f"{name}-{v}.res.json", **extra)
    dist, same, diff = {}, 0, []
    for j, a, b in zip(jobs, got, main):
        dist[a["rechecks"]] = dist.get(a["rechecks"], 0) + 1
        if a["rechecks"] <= 1:
            if (a["out"], a["err"], a["code"]) == (b["out"], b["err"], b["code"]):
                same += 1
            else:
                diff.append(j[-1])
    print(f"{name} {v}: runs {len(jobs)} rounds {dict(sorted(dist.items()))} "
          f"one-round identical to main {same} differ {len(diff)}; "
          f"withheld {sum(1 for a in got if a['rechecks'] >= 2)}")
    for d in diff[:10]: print("   DIFF", d)
