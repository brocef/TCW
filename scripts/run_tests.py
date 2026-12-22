"""Run the test suite as several pytest processes at once.

    python scripts/run_tests.py            # the whole suite
    python scripts/run_tests.py -j 4       # at most four at a time
    python scripts/run_tests.py tests/migrate tests/test_ids.py
    python scripts/run_tests.py --share 1/2   # half of the files, for one of two machines

Each process is the plain `pytest` command, started in the repository's root
on some of the test files, with a temporary folder of its own. A test file is
never split, so what its tests share stays in one process. The files are
handed out largest first, as processes become free.

One more process only collects the same files, and the run fails unless as many
tests report a result as it found: a file that is left out cannot pass
unnoticed. The output of a process that fails is printed whole, and its
temporary folder is kept.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
#: What pytest's last line counts a test under, once for each test.
OUTCOMES = ("passed", "failed", "skipped", "xfailed", "xpassed")
COUNT = re.compile(r"(\d+) (passed|failed|skipped|xfailed|xpassed|errors?)\b")
NO_TESTS = 5        # pytest's exit code when it collected none


def files_under(paths: list[str]) -> list[Path]:
    """The test files under `paths`, each once, as pytest finds them by name."""
    found: dict[Path, None] = {}
    root = ROOT.resolve()
    for text in paths:
        path = (root / text).resolve()
        if not path.exists() or not path.is_relative_to(root):
            raise SystemExit(f"run_tests: there is no {text} in this repository")
        for file in [path] if path.is_file() else sorted(
                {*path.rglob("test_*.py"), *path.rglob("*_test.py")}):
            found[file.relative_to(root)] = None
    return list(found)


def groups(files: list[Path], most: int) -> list[list[Path]]:
    """`files` in at most about `most` groups of a similar size, largest
    first. A large file is a group of its own."""
    sizes = {file: (ROOT / file).stat().st_size for file in files}
    share = sum(sizes.values()) / max(most, 1)
    out: list[list[Path]] = []
    held = 0.0
    for file in sorted(files, key=lambda f: (-sizes[f], f.as_posix())):
        if not out or held + sizes[file] > share:
            out.append([])
            held = 0.0
        out[-1].append(file)
        held += sizes[file]
    return out


def share_of(files: list[Path], share: tuple[int, int]) -> list[Path]:
    """The files of share `k` of `n`: every file is in exactly one of the `n`,
    whatever is added to the suite. They are dealt out by size, so the shares
    take about as long as each other."""
    k, n = share
    sizes = {file: (ROOT / file).stat().st_size for file in files}
    return sorted(files, key=lambda f: (-sizes[f], f.as_posix()))[k - 1::n]


def _share(text: str) -> tuple[int, int]:
    found = re.fullmatch(r"([1-9]\d*)/([1-9]\d*)", text)
    if found is None or int(found[1]) > int(found[2]):
        raise argparse.ArgumentTypeError(f"{text!r} is not a share such as 1/2")
    return int(found[1]), int(found[2])


def counts(output: str) -> dict[str, int]:
    """What the last line of a pytest run says, by outcome."""
    lines = [line for line in output.splitlines() if COUNT.search(line)]
    return {word: int(n) for n, word in COUNT.findall(lines[-1])} if lines else {}


def named(files: list[Path]) -> str:
    return " ".join(file.as_posix() for file in files)


def pytest_command() -> str:
    """The `pytest` installed with this Python, else the first on the PATH:
    the command itself, since `python -m pytest` also puts the current folder
    on the module search path."""
    beside = shutil.which("pytest", path=str(Path(sys.executable).parent))
    found = beside or shutil.which("pytest")
    if found is None:
        raise SystemExit("run_tests: pytest is not installed; run pip install -e '.[dev]'")
    return found


def run(command: list[str]) -> tuple[int, str, float]:
    start = time.monotonic()
    done = subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace")
    return done.returncode, done.stdout, time.monotonic() - start


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the tests in several processes.")
    parser.add_argument("paths", nargs="*", default=["tests"],
                        help="test files or folders (default: tests)")
    parser.add_argument("-j", "--jobs", type=int, default=min(os.cpu_count() or 1, 8),
                        help="how many at a time (default: %(default)s)")
    parser.add_argument("--share", type=_share, default=(1, 1), metavar="K/N",
                        help="run only share K of N equal ones, one for each machine")
    parser.add_argument("--times", action="store_true",
                        help="print how long each process took, with its files")
    args = parser.parse_args(argv)
    # A failure's output may hold a character this console cannot show, as on
    # GitHub's Windows machines (cp1252). It is printed escaped: stopping there
    # would hide which test failed.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    if args.jobs < 1:
        parser.error("--jobs takes 1 or more")
    pytest, files = pytest_command(), share_of(files_under(args.paths), args.share)
    if not files:
        raise SystemExit("run_tests: no test files there")
    temp = Path(tempfile.mkdtemp(prefix="tcw-tests-")).resolve()
    start = time.monotonic()
    parts = groups(files, args.jobs * 8)

    def part(n: int) -> tuple[int, str, float]:
        return run([pytest, "-q", "-p", "no:cacheprovider", f"--basetemp={temp / str(n)}",
                    *map(str, parts[n])])

    total: dict[str, int] = {}
    bad: list[int] = []
    with ThreadPoolExecutor(args.jobs) as pool:
        collected = pool.submit(run, [pytest, "--collect-only", "-q", "-p", "no:cacheprovider",
                                      *map(str, files)])
        for n, (code, output, seconds) in enumerate(pool.map(part, range(len(parts)))):
            for word, number in counts(output).items():
                total[word] = total.get(word, 0) + number
            if code not in (0, NO_TESTS):
                bad.append(n)
                print(output, flush=True)
                print(f"run_tests: exit code {code} from: pytest {named(parts[n])}", flush=True)
            else:
                shutil.rmtree(temp / str(n), ignore_errors=True)
            if args.times:
                print(f"{seconds:7.1f} s  {named(parts[n])}", flush=True)
    code, listing, _ = collected.result()
    expected = sum("::" in line for line in listing.splitlines())
    ran = sum(total.get(word, 0) for word in OUTCOMES)
    said = ", ".join(f"{number} {word}" for word, number in total.items()) or "no tests"
    print(f"{said} in {time.monotonic() - start:.0f} s, in {len(parts)} parts, "
          f"{args.jobs} at a time")
    if code:
        print(listing)
    wrong = bool(code) or ran != expected or not expected
    if wrong:
        print(f"run_tests: {expected} tests were collected and {ran} reported a result")
    if bad:
        print(f"run_tests: {len(bad)} parts failed; their temporary folders are in {temp}")
    else:
        shutil.rmtree(temp, ignore_errors=True)
    return 1 if bad or wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
