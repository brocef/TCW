import sys, tempfile
from pathlib import Path
sys.path.insert(0, "/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-166")
from tests.migrate.test_migrate_family_lookup import copies_layout, family_of
tmp = Path(tempfile.mkdtemp(dir="/private/tmp/claude-501/s/918814557299/scratchpad/r166"))
p = copies_layout(tmp, ["x", "g"], "../../other/x")
f = family_of(p["a"])
f._walk_to("\0")
print("after walk:", [b.code for b in f.blockers])
f.blockers[:] = []
print("member x:", f.member("x", "t", "f"), "blockers:", [b.code for b in f.blockers])
print("quiet x:", f.quiet("x"), "blockers:", [b.code for b in f.blockers])
