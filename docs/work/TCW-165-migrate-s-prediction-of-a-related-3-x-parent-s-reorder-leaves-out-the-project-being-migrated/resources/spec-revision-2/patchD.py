# Experiment only: recheck re-predicts EVERY project other than the active one (not only
# those in progress), with the reordered project's list as converted; B (MODE) and C included.
from tcw.migrate import config as _c
from tcw.store.base import load_order_of as _lo
import os as _os
_MODE = _os.environ.get("MODE", "recheck")
def _reach(self, pid):
    cache = self.__dict__.setdefault("_reach", {})
    if pid not in cache:
        from tcw.migrate.family import read_family
        m = self.family.quiet(pid)
        f2 = read_family(m.folder, pid, m.raw)
        f2._walk_to("\0")
        cache[pid] = {q for q, pl in f2.placed.items() if pl.here}
    return cache[pid]
_BG = _c._Converter._below_graphs
def _bg(self, pid, parents):
    saved = dict(self.reordered)
    try:
        out = _BG(self, pid, parents)
    finally:
        self.reordered.clear(); self.reordered.update(saved)
    if pid != self.family.active.id and (_MODE == "all" or getattr(self, "_in_recheck", False)):
        r = _reach(self, pid)
        out = [(q, g) for q, g in out if q in r]
    return out
_c._Converter._below_graphs = _bg
def _recheck(self, active_links):
    active = self.family.active.id
    self.memo[active] = list(active_links)
    self._in_recheck = True
    try:
        failed = set()
        for pid, (original, reordered) in list(self.reordered.items()):
            absent = frozenset(self.absent)
            hold = {q: self.memo.pop(q) for q in list(self.memo) if q != active}
            try:
                for qid, graph in self._below_graphs(pid, original):
                    before = _lo(qid, graph, missing=absent).ids
                    after = _lo(qid, {**graph, pid: _c._parent_links(reordered)}, missing=absent).ids
                    if before != after:
                        failed.add(pid); break
            finally:
                self.memo.clear(); self.memo.update(hold); self.memo[active] = list(active_links)
        return failed
    finally:
        self._in_recheck = False
        self.memo.pop(active, None)
_c._Converter.recheck = _recheck
