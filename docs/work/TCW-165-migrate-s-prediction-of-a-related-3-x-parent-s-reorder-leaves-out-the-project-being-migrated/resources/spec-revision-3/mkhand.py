"""Build the hand-made families from hand.json into DIR/<name>/: each file's
text, `git init` in each folder listed under repos, then the projects listed
under premigrate migrated in order with the tree given (main's)."""
import json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
spec, out, tree = json.load(open(sys.argv[1])), Path(sys.argv[2]), sys.argv[3]
jobs = []
for name, fam in spec.items():
    root = out / name
    for rel, text in fam["files"].items():
        (root / rel).mkdir(parents=True, exist_ok=True)
        (root / rel / "tcw-config.yaml").write_text(text)
    for rel in fam["repos"]:
        subprocess.run(["git", "init", "-q", str(root / rel)], check=True)
    jobs += [["migrate", "--no-jira", str(root / rel)] for rel in fam.get("premigrate", [])]
(out / "pre.json").write_text(json.dumps(jobs))
subprocess.run([sys.executable, "-I", str(HERE / "run.py"), tree, str(out / "pre.json"), str(out / "pre.res")], check=True)
bad = [j for j, r in zip(jobs, json.load(open(out / "pre.res"))) if r["code"] != 0]
print("premigrated", len(jobs), "failed", bad)
