"""usage: dry.py FAMDIR LISTS.json NAME
Dry-runs `tcw migrate --no-jira --dry-run` in every target of every family,
once with main's code (maintree) and once with the chosen design (patchE.py, FIX5=1, E3D=1, ANC=own), and
compares: for every run the variant settled in one round (withheld nothing),
is its output byte for byte main's? Also counts rounds, and reports pairs
recorded inside a trial that failed the re-check (TRIALSTAT)."""
import json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
PY = sys.executable
W = "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165"
fam, lists, name = Path(sys.argv[1]), json.load(open(sys.argv[2])), sys.argv[3]
rel = {"p": "ws", "c0": "ws/c0", "c1": "ws/c1", "gc": "ws/c0/gc"}
jobs = [["migrate", "--no-jira", "--dry-run", str(fam / s / rel.get(t, "far/" + t))]
        for s, v in lists.items() for t in v["targets"]]
jp = HERE / f"{name}.jobs.json"; jp.write_text(json.dumps(jobs))
def run(tree, out, **env):
    e = dict(os.environ); e.pop("PATCH", None); e.update(env)
    subprocess.run([PY, "-I", str(HERE / "run.py"), tree, str(jp), str(out)], check=True, env=e)
    return json.load(open(out))
variants = {"chosen": {"FIX5": "1", "E3D": "1", "ANC": "own"}}   # patchE.py with Design 2 (FIX5), 3.5 (E3D) and 3.6 (ANC=own)
main = run(str(HERE / "maintree"), HERE / f"{name}-main.res.json")
for v, extra in variants.items():
    ts = HERE / f"{name}-{v}.trial.jsonl"
    if ts.exists(): ts.unlink()
    got = run(W, HERE / f"{name}-{v}.res.json", PATCH=str(HERE / "patchE.py"), TRIALSTAT=str(ts), **extra)
    dist, same, diff = {}, 0, []
    for j, a, b in zip(jobs, got, main):
        dist[a["rechecks"]] = dist.get(a["rechecks"], 0) + 1
        if a["rechecks"] <= 1:
            if (a["out"], a["err"], a["code"]) == (b["out"], b["err"], b["code"]):
                same += 1
            else:
                diff.append(j[-1])
    trial = [json.loads(l) for l in ts.read_text().splitlines()] if ts.exists() else []
    tfail = [t for t in trial if t["trial_only_failing"]]
    tonly = sum(1 for t in trial if t["trial_only"])
    print(f"{name} {v}: runs {len(jobs)} rounds {dict(sorted(dist.items()))} "
          f"one-round identical to main {same} differ {len(diff)}; "
          f"rechecks with a trial-only pair {tonly}, with one failing {len(tfail)}")
    for d in diff[:10]: print("   DIFF", d)
    for t in tfail[:10]: print("   TRIALFAIL", t)
