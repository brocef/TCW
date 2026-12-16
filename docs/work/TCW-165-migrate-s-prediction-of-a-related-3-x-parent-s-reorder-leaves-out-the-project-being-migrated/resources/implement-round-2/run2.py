"""usage: run.py TREE JOBS.json OUT.json ; each job [argv..., cwd]; in-process tcw."""
import io, json, os, sys, contextlib
tree, jobs, out = sys.argv[1:4]
sys.path.insert(0, tree)
import tcw.cli
assert tcw.cli.__file__.startswith(tree), tcw.cli.__file__
from tcw.migrate import config
if os.environ.get("PATCH"): exec(open(os.environ["PATCH"]).read())
rounds = [0]
if hasattr(config._Converter, "recheck"):
    orig = config._Converter.recheck
    def counted(self, links):
        rounds[0] += 1
        return orig(self, links)
    config._Converter.recheck = counted
res = []
import hashlib
def digest(root):
    h = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d != ".git"]
        for f in fn:
            p = os.path.join(dp, f)
            h[os.path.relpath(p, root)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return h
for job in json.load(open(jobs)):
    *argv, cwd = job
    if argv == ["__digest__"]:
        res.append({"digest": digest(cwd)}); continue
    os.chdir(cwd)
    rounds[0] = 0
    e, o = io.StringIO(), io.StringIO()
    with contextlib.redirect_stderr(e), contextlib.redirect_stdout(o):
        try:
            code = tcw.cli.main(list(argv))
        except SystemExit as s:
            code = s.code if isinstance(s.code, int) else 1
        except Exception as x:
            code = "EXC " + repr(x)
    res.append({"code": code, "out": o.getvalue(), "err": e.getvalue(), "rechecks": rounds[0]})
json.dump(res, open(out, "w"))
