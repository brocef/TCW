# Experiment only (cause B): a related project's reorder is checked only against
# the projects below it that its own `tcw migrate` family walk would place.
# MODE=recheck: only in recheck; MODE=all: also in _keep_every_order's check.
import os as _os
exec(open("/private/tmp/claude-501/s/918814557299/scratchpad/spec165/patchA.py").read())
from tcw.migrate import config as _c
_MODE = _os.environ.get("MODE", "recheck")
_BG = _c._Converter._below_graphs
def _reach(self, pid):
    cache = self.__dict__.setdefault("_reach", {})
    if pid not in cache:
        from tcw.migrate.family import read_family
        m = self.family.quiet(pid)
        f2 = read_family(m.folder, pid, m.raw)
        f2._walk_to("\0")
        cache[pid] = {q for q, pl in f2.placed.items() if pl.here}
    return cache[pid]
def _bg(self, pid, parents):
    out = _BG(self, pid, parents)
    if pid == self.family.active.id:
        return out
    if _MODE == "all" or getattr(self, "_in_recheck", False):
        r = _reach(self, pid)
        out = [(q, g) for q, g in out if q in r]
    return out
_c._Converter._below_graphs = _bg
_RC = _c._Converter.recheck
def _rc(self, links):
    self._in_recheck = True
    try:
        return _RC(self, links)
    finally:
        self._in_recheck = False
_c._Converter.recheck = _rc
