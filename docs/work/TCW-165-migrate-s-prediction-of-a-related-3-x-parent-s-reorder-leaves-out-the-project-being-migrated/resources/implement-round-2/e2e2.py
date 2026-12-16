"""e2e.py plus a digest of every file of the family (outside .git) after the first run and after the last; usage: e2e2.py TREE CASES.json OUT.json [PATCH]
CASES: list of {name, base (a family folder, copied), first (rel), rest ([rel...]),
validate (rel)}. Migrates `first`, then each of `rest`, then runs `tcw validate`
in `validate`; reports the order named by the first run's D8 load-order line
and by validate's load-order warning (None when there is none), and the number
of rounds the first run took. Runs in one process (run.py)."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
PY = sys.executable
tree, cases_path, out_path = sys.argv[1:4]
patch = sys.argv[4] if len(sys.argv) > 4 else ""
cases = json.load(open(cases_path))
work = Path(tempfile.mkdtemp(prefix="e2e-", dir=os.environ.get("WORKDIR", str(HERE / "work"))))
order_re = re.compile(r"load order: .*?using depth-first order ([^;\n]+)")
jobs, meta = [], []
for i, c in enumerate(cases):
    d = work / str(i)
    shutil.copytree(c["base"], d, symlinks=True)
    jobs.append(["migrate", "--no-jira", str(d / c["first"])]); meta.append((i, "first"))
    jobs.append(["__digest__", str(d)]); meta.append((i, "dfirst"))
    for r in c["rest"]:
        jobs.append(["migrate", "--no-jira", str(d / r)]); meta.append((i, "rest"))
    jobs.append(["__digest__", str(d)]); meta.append((i, "dlast"))
    jobs.append(["validate", str(d / c["validate"])]); meta.append((i, "validate"))
jp = work / "jobs.json"; jp.write_text(json.dumps(jobs))
env = dict(os.environ); env.pop("PATCH", None)
if patch: env["PATCH"] = patch
subprocess.run([PY, "-I", str(HERE / "run2.py"), tree, str(jp), str(work / "res.json")], check=True, env=env)
res = json.loads((work / "res.json").read_text())
got = [{"name": c["name"], "first": None, "validate": None, "restfail": 0, "rounds": 0, "firstcode": None, "restrounds": 0} for c in cases]
for (i, kind), r in zip(meta, res):
    g = got[i]
    if kind == "first":
        m = [l for l in r["err"].splitlines() if l.startswith("  D8 ") and "load order" in l]
        g["first"] = order_re.search(m[0]).group(1).strip() if m else None
        g["firstcode"] = r["code"]; g["rounds"] = r["rechecks"]
    elif kind in ("dfirst", "dlast"):
        g[kind] = r["digest"]
    elif kind == "rest":
        g["restfail"] += r["code"] != 0
        g["restrounds"] = max(g["restrounds"], r["rechecks"])
    else:
        m = order_re.search(r["out"] + r["err"])
        g["validate"] = m.group(1).strip() if m else None
json.dump(got, open(out_path, "w"), indent=0)
shutil.rmtree(work)
ok = sum(1 for g in got if g["first"] == g["validate"])
print(out_path, "agree", ok, "of", len(got))
