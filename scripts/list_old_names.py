#!/usr/bin/env python3
"""Write the names that TCW 2.8.1 and 3.0.0 really had, for the test of the
guide that leads from one to the other (TCW-91).

    python scripts/list_old_names.py            # write tests/data/old-names.json
    python scripts/list_old_names.py --print    # print it instead

The names are read from the two versions' own source, taken from this
repository's tags `v2.8.1` and `v3.0.0`: each command with its long flags, and
the hook variables; for 2.8.1 also the resolutions. The result is kept in the
repository, because CI checks out without tags. Contributor tooling: it runs
the old source, in a process of its own, and changes nothing but that file.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KEPT = REPO / "tests" / "data" / "old-names.json"
VERSIONS = ("2.8.1", "3.0.0")

# Run with the old source first on the module path.
READ = r'''
import argparse, json, re, sys
from pathlib import Path
import tcw
from tcw.cli import build_parser
root = Path(sys.argv[1]).resolve()
assert Path(tcw.__file__).resolve().parent == root / "tcw", tcw.__file__

def flags(parser):
    return sorted(o for a in parser._actions for o in a.option_strings
                  if o.startswith("--") and o != "--help")

def leaves(parser, words=()):
    groups = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    if words and (not groups or not groups[0].required):
        yield " ".join(words), flags(parser)
    for group in groups:
        for name, sub in group.choices.items():
            yield from leaves(sub, (*words, name))

named = set()
for file in ("hooks.py", "resolve.py", "advance.py"):
    path = root / "tcw" / "work" / file
    if path.is_file():
        named |= set(re.findall(r'"(TCW_[A-Z_]+)"', path.read_text(encoding="utf-8")))
out = {"commands": dict(leaves(build_parser())), "hook-variables": sorted(named)}
from tcw.store import base
if hasattr(base, "WORK_RESOLUTIONS"):
    out["resolutions"] = sorted(base.WORK_RESOLUTIONS)
print(json.dumps(out))
'''


def names_of(version: str) -> dict:
    """The names in the source tagged `v<version>`. Raises
    `subprocess.CalledProcessError` when the tag is not here."""
    packed = subprocess.run(["git", "-C", str(REPO), "archive", f"v{version}", "tcw"],
                            check=True, capture_output=True).stdout
    with tempfile.TemporaryDirectory() as folder:
        with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
            tar.extractall(folder, filter="data")
        env = {k: v for k, v in os.environ.items() if not k.startswith("TCW_")}
        env.update(PYTHONPATH=os.pathsep.join(
            [folder, *(p for p in sys.path if p and Path(p).resolve() != REPO)]),
            PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        done = subprocess.run([sys.executable, "-P", "-c", READ, folder], check=True,
                              capture_output=True, text=True, encoding="utf-8",
                              env=env, cwd=folder)
    return json.loads(done.stdout)


def rendered() -> str:
    return json.dumps({version: names_of(version) for version in VERSIONS}, indent=4) + "\n"


def main(argv: list[str]) -> int:
    if argv not in ([], ["--print"]):
        print(__doc__, file=sys.stderr)
        return 2
    text = rendered()
    if argv:
        print(text, end="")
        return 0
    KEPT.parent.mkdir(parents=True, exist_ok=True)
    KEPT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {KEPT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
