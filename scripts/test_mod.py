"""Check and test the plugin's mod: the code under `hooks/mod/` that runs inside
Claude Code and draws in its interface.

    python scripts/test_mod.py

It needs the `claude` command, and neither a login nor the network. It copies
the plugin to a temporary folder, because `claude plugin test` runs every
`*.test.ts` under the folder it is given, and in this repository that would
include the web app's. There it runs:

1. `claude plugin validate`, which reads the manifest and the mod as Claude Code
   does, and lists every call the mod makes to Claude Code. The run fails when
   that list holds a call that would send a message for the person, when more than
   one function reads or fills the prompt box, or when the mod's code has a type error,
   which Claude Code only warns about.
2. `claude plugin test`, which runs the mod's own tests.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
#: What of the plugin the two commands read.
COPIED = (".claude-plugin", "hooks", "skills", "LICENSE")
#: Calls that speak for the person. The mod never makes one.
REFUSED = ("$.prompt.submit", "$.session.send")
#: The calls that read the prompt box, and put text in it, which the person then reads and
#: sends. The names after each are those of the functions that make it; without any, a
#: function that has no name makes it too.
IN_THE_BOX = re.compile(r"(\$\.prompt\.(?:read|fill))\b(?: \(via ([^)]*)\))?")
#: The one function that may make them. This goes by its name, so `tests/test_test_mod.py`
#: also checks that the mod has only one function of that name.
FILLER = "putInPrompt"
#: How `claude plugin validate` starts the list of calls a mod makes.
CALLS = "register.tsx calls:"
#: A type error in the mod's code, as `claude plugin validate` prints it.
TYPE_ERROR = re.compile(r"\S.*\berror TS\d+:.*")


def problem_with(report: str) -> str | None:
    """What is wrong with what `claude plugin validate` printed, if anything."""
    if CALLS not in report:
        return ("claude plugin validate did not list the calls the mod makes, so "
                "they could not be checked")
    made = [call for call in REFUSED if call in report]
    if made:
        return f"the mod may not speak for the person, and calls {', '.join(made)}"
    for call, via in IN_THE_BOX.findall(report):
        if via != FILLER:
            return f"only {FILLER} may call {call}, and another function does"
    errors = [found.strip("❯ ") for found in TYPE_ERROR.findall(report)]
    if errors:
        return "\n  ".join(["the mod's code has type errors:", *errors])
    return None


def main() -> int:
    claude = shutil.which("claude")
    if claude is None:
        print("test_mod: the claude command is not installed; "
              "run npm install -g @anthropic-ai/claude-code", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory(prefix="tcw-mod-") as temp:
        plugin = Path(temp, "tcw")
        plugin.mkdir()
        for name in COPIED:
            source = ROOT / name
            (shutil.copytree if source.is_dir() else shutil.copy)(source, plugin / name)
        # Settings of its own, so nobody's own plugins or settings take part.
        env = {**os.environ, "CLAUDE_CONFIG_DIR": str(Path(temp, "settings"))}

        def run(verb: str) -> tuple[int, str]:
            done = subprocess.run([claude, "plugin", verb, str(plugin)], env=env,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, encoding="utf-8",
                                  errors="replace")
            print(done.stdout, flush=True)
            return done.returncode, done.stdout

        code, report = run("validate")
        problem = problem_with(report)
        if code or problem:
            print(f"test_mod: {problem or 'claude plugin validate failed'}", file=sys.stderr)
            return 1
        code, _ = run("test")
        if code:
            print("test_mod: claude plugin test failed", file=sys.stderr)
        return 1 if code else 0


if __name__ == "__main__":
    # The report holds characters some consoles cannot show, as on Windows.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
