# Experiment only: re-predict in-progress projects under the original list in recheck.
from tcw.migrate import config
from tcw.store.base import load_order_of
K = config._Converter._keep_every_order
def keep(self, pid, rel):
    before = set(self.reordered)
    K(self, pid, rel)
    if pid in self.reordered and not hasattr(self, "inprog"):
        self.inprog = {}
    if pid in self.reordered:
        self.inprog[pid] = set(self.converting) - {pid, self.family.active.id}
config._Converter._keep_every_order = keep
def recheck(self, active_links):
    active = self.family.active.id
    self.memo[active] = list(active_links)
    try:
        failed = set()
        for pid, (original, reordered) in list(self.reordered.items()):
            absent = frozenset(self.absent)
            hold = {q: self.memo.pop(q) for q in getattr(self, "inprog", {}).get(pid, ()) if q in self.memo}
            try:
                for qid, graph in self._below_graphs(pid, original):
                    before = load_order_of(qid, graph, missing=absent).ids
                    after = load_order_of(qid, {**graph, pid: config._parent_links(reordered)}, missing=absent).ids
                    if before != after:
                        failed.add(pid); break
            finally:
                self.memo.update(hold)
        return failed
    finally:
        self.memo.pop(active, None)
config._Converter.recheck = recheck
