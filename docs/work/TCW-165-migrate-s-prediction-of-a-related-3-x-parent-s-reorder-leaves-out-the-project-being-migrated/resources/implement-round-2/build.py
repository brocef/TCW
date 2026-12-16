"""usage: build.py LISTS.json OFF DIR TREE
Rebuild families with gen.py (environment OFF as given; the file text does not
depend on THREE) and migrate, in each, the far projects LISTS.json names under
"premigrate", in that order, with the code at TREE. LISTS.json: {seed:
{"premigrate": [ids], "targets": [ids]}}."""
import json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
lists, off, out, tree = json.load(open(sys.argv[1])), sys.argv[2], Path(sys.argv[3]), sys.argv[4]
out.mkdir(parents=True, exist_ok=True)
jobs = []
for seed, spec in lists.items():
    d = out / seed
    subprocess.run([sys.executable, "-I", str(HERE / "gen.py"), seed, str(d)], check=True,
                   env=dict(os.environ, OFF=off), stdout=subprocess.DEVNULL)
    jobs += [["migrate", "--no-jira", str(d / "far" / n)] for n in spec["premigrate"]]
(out / "pre.json").write_text(json.dumps(jobs))
subprocess.run([sys.executable, "-I", str(HERE / "run2.py"), tree, str(out / "pre.json"), str(out / "pre.res")], check=True)
bad = [j for j, r in zip(jobs, json.load(open(out / "pre.res"))) if r["code"] != 0]
print("families", len(lists), "premigrated", len(jobs), "failed", len(bad))
