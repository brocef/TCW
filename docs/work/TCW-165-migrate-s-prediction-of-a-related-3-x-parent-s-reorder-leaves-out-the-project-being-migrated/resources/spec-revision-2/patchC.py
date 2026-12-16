# Experiment only: A + B (MODE) + reorders recorded during a trial conversion inside
# _below_graphs are forgotten with the trial's predictions.
exec(open("/private/tmp/claude-501/s/918814557299/scratchpad/spec165/patchB.py").read())
_BG2 = _c._Converter._below_graphs
def _bgc(self, pid, parents):
    saved = dict(self.reordered)
    try:
        return _BG2(self, pid, parents)
    finally:
        self.reordered.clear(); self.reordered.update(saved)
_c._Converter._below_graphs = _bgc
