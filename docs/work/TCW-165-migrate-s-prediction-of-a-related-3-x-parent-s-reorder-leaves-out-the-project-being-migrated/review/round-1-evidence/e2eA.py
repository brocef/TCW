import json, subprocess, sys, shutil, re
from pathlib import Path
F = Path("/private/tmp/claude-501/s/918814557299/scratchpad/fuzz165")
PY = "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165/.venv/bin/python"
TREES = {"new": "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165"}; _X={
         "old": "/private/tmp/claude-501/s/918814557299/scratchpad/tcw165-onmain"}
st = json.loads((F / "state.json").read_text())
pick = [tuple(x) for x in json.loads(sys.argv[1])]
fam = F / "fam"
order_re = re.compile(r"(?:load order: .*?using depth-first order ([^;]+);)")
for which, tree in TREES.items():
    base = F / f"e2e-{which}"; shutil.rmtree(base, ignore_errors=True); base.mkdir()
    jobs, meta = [], []
    for s, t in pick:
        d = base / f"{s}-{t}"; shutil.copytree(fam / str(s), d, symlinks=True)
        targets = st["specs"][str(s)]["targets"]
        rel = lambda p: str(d / Path(p).relative_to(fam / str(s)))
        jobs.append(["migrate", "--no-jira", rel(targets[t])]); meta.append((s, t, "first"))
        for o, p in targets.items():
            if o != t:
                jobs.append(["migrate", "--no-jira", rel(p)]); meta.append((s, t, "rest"))
        jobs.append(["validate", rel(targets[t])]); meta.append((s, t, "validate"))
    (F / f"e2e-{which}.jobs").write_text(json.dumps(jobs))
    subprocess.run([PY, "-I", str(F / "run.py"), tree, str(F / f"e2e-{which}.jobs"), str(F / f"e2e-{which}.res")], check=True)
    res = json.loads((F / f"e2e-{which}.res").read_text())
    got = {}
    for (s, t, kind), r in zip(meta, res):
        g = got.setdefault((s, t), {"first": None, "validate": None, "restfail": 0})
        text = r["out"] + r["err"]
        if kind == "first":
            m = [l for l in r["err"].splitlines() if l.startswith("  D8 ")]
            g["first"] = order_re.search(m[0]).group(1) if m else None
            g["firstcode"] = r["code"]
        elif kind == "rest":
            g["restfail"] += r["code"] != 0
        else:
            m = order_re.search(text)
            g["validate"] = m.group(1) if m else None
    ok = sum(1 for g in got.values() if g["first"] == g["validate"])
    print(which, "agree", ok, "of", len(got))
    for k, g in got.items():
        if g["first"] != g["validate"]:
            print("  MISMATCH", which, k, "migrate:", g["first"], "| validate:", g["validate"], "| later failures:", g["restfail"], "first code", g["firstcode"])
