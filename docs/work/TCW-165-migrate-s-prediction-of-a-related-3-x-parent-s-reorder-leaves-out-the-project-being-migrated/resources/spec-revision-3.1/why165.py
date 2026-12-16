import os, sys, io, contextlib
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[2])
import tcw.cli
from tcw.migrate import config
os.environ.update(ANC="own", FIX5="1", E3D="1", SEED="orig")
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "patchF.py")).read())
F = _fails
def show(self, pid, original, reordered, active_links):
    ids = lambda l: [x.id for x in l]
    os.environ.pop("ALT", None); a = F(self, pid, original, reordered, active_links)
    os.environ["ALT"] = "1"
    member = self.family.quiet(pid)
    b = F(self, pid, original, reordered, active_links)
    os.environ.pop("ALT", None)
    print("pair", pid, ids(original), "->", ids(reordered), "| active", ids(active_links), "| chosen fails", a, "| alt fails", b, file=sys.__stdout__)
    return a
_fails = show
def _recheck(self, active_links):
    return {p for p, (o, r) in list(self.reordered.items()) if _fails(self, p, o, r, active_links)}
config._Converter.recheck = _recheck
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    tcw.cli.main(["migrate", "--no-jira", "--dry-run"])
