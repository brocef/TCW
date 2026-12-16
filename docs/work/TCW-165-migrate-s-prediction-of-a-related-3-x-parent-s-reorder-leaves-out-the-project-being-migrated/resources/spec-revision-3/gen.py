"""Build one random 3.x family on disk. usage: gen.py SEED DIR -> prints JSON
{premigrate: [...dirs in order], targets: {id: dir}}"""
import json, random, subprocess, sys
from pathlib import Path
seed, root = int(sys.argv[1]) + int(__import__("os").environ.get("OFF","0")), Path(sys.argv[2])
rng = random.Random(seed)
k = rng.randint(3, 5)
ns = [f"n{i}" for i in range(k)]
cfg = {}
def up(block, rel):  # block: list of (id, relpath)
    return "  upstream:\n" + "".join(f"    {i}: {rel}{i}\n" for i in block) if block else ""
three = {}
for i, n in enumerate(ns):
    later = ns[i+1:]
    par = rng.sample(later, rng.randint(0, min(2, len(later))))
    body = f"id: {n}\n" + (("projects:\n" + up(par, "../")) if par else "")
    d = root / "far" / n
    cfg[d] = body
    three[n] = rng.random() < float(__import__("os").environ.get("THREE","0.4"))      # stays 3.x
pp = rng.sample(ns, rng.randint(2, min(3, k)))
m = rng.randint(1, 2)
kids = [f"c{i}" for i in range(m)]
cfg[root / "ws"] = ("id: p\nprojects:\n  children:\n" + "".join(f"    {c}: {c}\n" for c in kids)
                    + up(pp, "../far/"))
gc = rng.random() < 0.5
for c in kids:
    u = rng.sample(ns, rng.randint(0, 2))
    parent = "  parent:\n    p: ..\n"
    extra = "  children:\n    gc: gc\n" if (gc and c == "c0") else ""
    blocks = [parent, up(u, "../../far/")]
    rng.shuffle(blocks)
    cfg[root / "ws" / c] = f"id: {c}\nprojects:\n" + "".join(blocks) + extra
if gc:
    u = rng.sample(ns, rng.randint(0, 2))
    blocks = ["  parent:\n    c0: ..\n", up(u, "../../../far/")]
    rng.shuffle(blocks)
    cfg[root / "ws/c0/gc"] = "id: gc\nprojects:\n" + "".join(blocks)
for d, body in cfg.items():
    d.mkdir(parents=True, exist_ok=True)
    (d / "tcw-config.yaml").write_text(body)
for d in [root / "far" / n for n in ns] + [root / "ws"]:
    subprocess.run(["git", "init", "-q", str(d)], check=True)
pre = [str(root / "far" / n) for n in reversed(ns) if not three[n]]
targets = {n: str(root / "far" / n) for n in ns if three[n]}
targets["p"] = str(root / "ws")
for c in kids:
    targets[c] = str(root / "ws" / c)
if gc:
    targets["gc"] = str(root / "ws/c0/gc")
print(json.dumps({"premigrate": pre, "targets": targets}))
