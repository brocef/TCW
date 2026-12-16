"""usage: lists.py OFF THREE N OUT.json -- the premigrate and target lists gen.py
gives for seeds 0..N-1 with that OFF and THREE (gen.py's own JSON, by ID)."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
off, three, n, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
res = {}
with tempfile.TemporaryDirectory() as t:
    for s in range(n):
        j = json.loads(subprocess.check_output([sys.executable, "-I", str(HERE / "gen.py"), str(s), f"{t}/{s}"],
                                               env=dict(os.environ, OFF=off, THREE=three)))
        res[str(s)] = {"premigrate": [Path(p).name for p in j["premigrate"]], "targets": list(j["targets"])}
json.dump(res, open(out, "w"), separators=(",", ":"))
print(out, len(res))
