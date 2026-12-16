"""usage: e2e.py NAME PICKS.json [PATCH] -- migrate target first, then the rest, validate target."""
import json, subprocess, sys, shutil, re, os
from pathlib import Path
F = Path("/private/tmp/claude-501/s/918814557299/scratchpad/fuzz165")
X = Path("/private/tmp/claude-501/s/918814557299/scratchpad/spec165")
PY = "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165/.venv/bin/python"
TREE = os.environ.get("TREE", "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165")
name, picks = sys.argv[1], [tuple(x) for x in json.load(open(sys.argv[2]))]
patch = sys.argv[3] if len(sys.argv) > 3 else ""
order = os.environ.get("ORDER", "dict")   # dict: targets order; parents: far highest first, then p, c*, gc
st = json.loads((F / "state.json").read_text())
fam = F / "fam"
order_re = re.compile(r"(?:load order: .*?using depth-first order ([^;]+);)")
base = X / f"e2e-{name}"; shutil.rmtree(base, ignore_errors=True); base.mkdir()
jobs, meta = [], []
for s, t in picks:
    d = base / f"{s}-{t}"; shutil.copytree(fam / str(s), d, symlinks=True)
    targets = st["specs"][str(s)]["targets"]
    rel = lambda p: str(d / Path(p).relative_to(fam / str(s)))
    jobs.append(["migrate", "--no-jira", rel(targets[t])]); meta.append((s, t, "first"))
    rest = [o for o in targets if o != t]
    if order == "parents":
        key = lambda o: (0, -int(o[1:])) if o.startswith("n") else (1, ["p","c0","c1","gc"].index(o))
        rest.sort(key=key)
    for o in rest:
        jobs.append(["migrate", "--no-jira", rel(targets[o])]); meta.append((s, t, "rest"))
    jobs.append(["validate", rel(targets[t])]); meta.append((s, t, "validate"))
(X / f"{name}.jobs").write_text(json.dumps(jobs))
env = dict(os.environ); env.pop("PATCH", None)
if patch: env["PATCH"] = patch
subprocess.run([PY, "-I", str(X / "run.py"), TREE, str(X / f"{name}.jobs"), str(X / f"{name}.res")], check=True, env=env)
res = json.loads((X / f"{name}.res").read_text())
got = {}
for (s, t, kind), r in zip(meta, res):
    g = got.setdefault((s, t), {"first": None, "validate": None, "restfail": 0, "rounds": 0})
    text = r["out"] + r["err"]
    if kind == "first":
        m = [l for l in r["err"].splitlines() if l.startswith("  D8 ")]
        g["first"] = order_re.search(m[0]).group(1) if m else None
        g["firstcode"] = r["code"]; g["rounds"] = r["rechecks"]
    elif kind == "rest":
        g["restfail"] += r["code"] != 0
    else:
        m = order_re.search(text)
        g["validate"] = m.group(1) if m else None
ok = sum(1 for g in got.values() if g["first"] == g["validate"])
print(name, "agree", ok, "of", len(got))
json.dump({f"{k[0]}-{k[1]}": g for k, g in got.items()}, open(X / f"{name}.summary.json", "w"))
for k, g in got.items():
    if g["first"] != g["validate"]:
        print("  MISMATCH", k, "migrate:", g["first"], "| validate:", g["validate"], "| later failures:", g["restfail"], "code", g["firstcode"], "rounds", g["rounds"])
