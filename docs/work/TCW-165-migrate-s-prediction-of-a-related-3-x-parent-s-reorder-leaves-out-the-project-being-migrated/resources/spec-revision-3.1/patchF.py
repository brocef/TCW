# Experiment only (spec revision 3): the re-check asks R's own run directly.
# For each recorded pair (R, original, reordered), a family is read from R's
# folder exactly as `tcw migrate` run in R reads one (read_family), a fresh
# _Converter is made over it with R marked as being converted (as in R's own
# run), the active project's final links are put into that converter's
# predictions when R's walk places the active project on this machine, and
# that converter's _below_graphs(R, original) gives the projects to compare.
# Nothing of the active family's state is touched by the check.
# Env: E3D=1 also forgets reorders recorded during a trial (Design 3d);
#      FIX5=1 keeps the active project's final links in the memo for the rest
#      of plan_links, so _below and A8 never convert it again (finding 5);
#      ANC=1 puts this run's own predictions of R's 3.x ancestors into the
#      second converter, rather than predicting them again there (cause D);
#      TRIALSTAT=path appends one JSON line per run: pairs recorded in a trial,
#      and how many of those fail the check.
import os as _os, json as _json
from tcw.migrate import config as _c
from tcw.migrate.family import read_family as _rf
from tcw.store.base import load_order_of as _lo

def _fails(self, pid, original, reordered, active_links):
    active = self.family.active.id
    member = self.family.quiet(pid)
    f2 = _rf(member.folder, pid, member.raw)
    f2._walk_to("\0")
    c2 = _c._Converter(f2)
    c2.converting.add(pid)
    pl = f2.placed.get(active)
    if pl is not None and pl.here:
        f2.predicted[active] = list(active_links)
    if _os.environ.get("ANC") == "own":
        # R's ancestors are migrated before R (parents first), each by its own
        # run, which sees its own ancestors already migrated the same way:
        # predict each 3.x ancestor by a converter over its own family, with
        # its ancestors put in first (cause D). Placement of each ancestor
        # comes from the family of the project that names it.
        cache = self.__dict__.setdefault("_own_cache", {})
        def seed(conv, member):
            for rel in member.relations() if member.three_x else []:
                if rel.kind == "children":
                    continue
                m = conv.family.quiet(rel.id)
                if m is None or rel.id == active:
                    continue
                conv.memo[rel.id] = own(m)
        def own(member):
            if member.id in cache:
                return cache[member.id]
            if not member.three_x:
                from tcw.store.links import parse_parents
                found = _c._from_parent_links(parse_parents(member.raw.get("parents"), ".")[0] or [])
                cache[member.id] = found
                fam = None
            else:
                cache[member.id] = []                 # a loop reads as no parents
                fam = _rf(member.folder, member.id, member.raw)
                conv = _c._Converter(fam)
                fam._walk_to("\0")
                at = fam.placed.get(active)
                if at is not None and at.here:
                    fam.predicted[active] = list(active_links)
                seed(conv, fam.active)
                found = list(conv.convert(fam.active).relations.parents)
                cache[member.id] = found
            return found
        old_ids = [rel.id for rel in member.relations()
                   if rel.kind != "children" and rel.id != active]
        new_ids = [l.id for l in original if l.id != active]
        if _os.environ.get("SEEDSTAT") and set(old_ids) != set(new_ids):
            with open(_os.environ["SEEDSTAT"], "a") as fh:
                fh.write(_json.dumps({"cwd": _os.getcwd(), "R": pid, "relations": sorted(old_ids),
                                      "original": sorted(new_ids)}) + "\n")
        for rid in (new_ids if _os.environ.get("SEED") == "orig" else old_ids):
            m = f2.quiet(rid)
            if m is not None:
                f2.predicted[rid] = own(m)
    if _os.environ.get("ANC") == "1":
        # R's ancestors are migrated before R (parents first), each by its own
        # run; R's run reads them as written. Take this run's own predictions
        # of them, from the memo only (nothing is converted here).
        seen, frontier = set(), [l.id for l in original]
        while frontier:
            q = frontier.pop()
            if q in seen or q == pid:
                continue
            seen.add(q)
            if q in self.memo and q != active:
                f2.predicted[q] = list(self.memo[q])
                frontier += [l.id for l in self.memo[q]]
    if _os.environ.get("ALT") == "1":
        # The review's alternative: convert R itself in its own family and
        # withhold whenever R's own run would not write `reordered`.
        c2.converting.discard(pid)
        got = list(c2.convert(f2.active).relations.parents)
        return got != list(reordered)
    for qid, graph in c2._below_graphs(pid, original):
        absent = frozenset(c2.absent)
        before = _lo(qid, graph, missing=absent).ids
        after = _lo(qid, {**graph, pid: _c._parent_links(reordered)}, missing=absent).ids
        if before != after:
            return True
    return False

_BG = _c._Converter._below_graphs
def _bg(self, pid, parents):
    self.__dict__.setdefault("_depth", 0)
    saved = dict(self.reordered)
    self._depth += 1
    try:
        return _BG(self, pid, parents)
    finally:
        self._depth -= 1
        if _os.environ.get("E3D") == "1":
            self.reordered.clear(); self.reordered.update(saved)
_c._Converter._below_graphs = _bg

_KE = _c._Converter._keep_every_order
def _ke(self, project_id, relations):
    before = self.reordered.get(project_id)
    _KE(self, project_id, relations)
    after = self.reordered.get(project_id)
    if after is not None and after is not before:
        self.__dict__.setdefault("_origin", {})[project_id] = getattr(self, "_depth", 0)
_c._Converter._keep_every_order = _ke

def _recheck(self, active_links):
    failed = set()
    for pid, (original, reordered) in list(self.reordered.items()):
        if _fails(self, pid, original, reordered, active_links):
            failed.add(pid)
    st = _os.environ.get("TRIALSTAT")
    if st:
        origin = getattr(self, "_origin", {})
        trial_only = [p for p in self.reordered if origin.get(p, 0) > 0]
        tf = [p for p in trial_only if p in failed]
        with open(st, "a") as fh:
            fh.write(_json.dumps({"cwd": _os.getcwd(), "trial_only": trial_only,
                                  "trial_only_failing": tf, "failed": sorted(failed)}) + "\n")
    return failed
_c._Converter.recheck = _recheck

if _os.environ.get("FIX5") == "1":
    _CS = _c._convert_settled
    def _cs(family):
        conv, out = _CS(family)
        if not out.relations.blockers:
            family.predicted[family.active.id] = list(out.relations.parents)
        return conv, out
    _c._convert_settled = _cs
    _PL = _c.plan_links
    def _pl(root, project_id, mapping, family):
        try:
            return _PL(root, project_id, mapping, family)
        finally:
            family.predicted.pop(family.active.id, None)
    _c.plan_links = _pl
