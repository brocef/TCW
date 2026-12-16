exec(open("/private/tmp/claude-501/s/918814557299/scratchpad/r3/patchE.py").read())
_BGx = _c._Converter._below_graphs
_F = _fails
def _fails2(self, pid, original, reordered, active_links):
    print("CHECK", pid, [l.id for l in original], "->", [l.id for l in reordered], "memo:", {k: [l.id for l in v] for k, v in self.memo.items()})
    orig_bg = _c._Converter._below_graphs
    def bg(conv, p, parents):
        out = orig_bg(conv, p, parents)
        if conv is not self and p == pid:
            for q, g in out:
                b = _lo(q, g, missing=frozenset(conv.absent))
                a = _lo(q, {**g, pid: _c._parent_links(reordered)}, missing=frozenset(conv.absent))
                print("   below", q, {k: [x.id for x in v] for k, v in g.items()}, "before", b.ids, "after", a.ids)
        return out
    _c._Converter._below_graphs = bg
    try:
        return _F(self, pid, original, reordered, active_links)
    finally:
        _c._Converter._below_graphs = orig_bg
_c._Converter.recheck.__globals__["_fails"] = _fails2
