#!/usr/bin/env python3
"""Cut a new tcw version, deterministically.

    python scripts/cut_version.py <patch|minor|major|X.Y.Z>
    python scripts/cut_version.py --check

Bumps the version in all 5 version-bearing files in lockstep, combines the
entry files in `docs/{changelogs,release-notes}/upcoming/` into each folder's
`v{version}.md` (deleting them, keeping the folder's README.md), then commits
and tags. Does NOT push — publishing stays a human step.

The release commit gets two tags. `v{version}` publishes when it is pushed;
`tcw--v{version}` is the one Claude Code looks for when another plugin asks for a
range of TCW versions.

Naming the current version (X.Y.Z equal to what the files hold) cuts it
without bumping, when it has no tag yet; while it has none, patch, minor and
major are refused, since they would skip it.

`--check` changes nothing. It says whether the last finished CI run on `main`
failed, and which recently pushed version tags are not on PyPI. A cut prints
the same notices first and goes on: they inform, and never stop a release.

The version string lives in 5 files (see CLAUDE.md "Versioning");
`.agents/plugins/marketplace.json` deliberately carries none and is untouched.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

# file → regex capturing the version (one match expected per file)
VERSION_FILES = {
    "pyproject.toml":                  r'(?m)^version = "([0-9]+\.[0-9]+\.[0-9]+)"',
    "tcw/__init__.py":                 r'__version__ = "([0-9]+\.[0-9]+\.[0-9]+)"',
    ".claude-plugin/plugin.json":      r'"version": "([0-9]+\.[0-9]+\.[0-9]+)"',
    ".claude-plugin/marketplace.json": r'"version": "([0-9]+\.[0-9]+\.[0-9]+)"',
    ".codex-plugin/plugin.json":       r'"version": "([0-9]+\.[0-9]+\.[0-9]+)"',
}

# Before the version in the tag Claude Code resolves a dependent plugin's range
# against: `<plugin name>--v<version>`.
PLUGIN_TAG = "tcw--v"

# upcoming entry folder → the section headings that lead its combined document,
# in this order; every other heading follows in the order it first appears.
UPCOMING = {
    "docs/changelogs/upcoming": ("Added", "Changed", "Fixed", "Removed", "Internal"),
    # How to upgrade is what a reader needs before anything else.
    "docs/release-notes/upcoming": ("Upgrading",),
}
# Drafting guidance for whoever writes an entry; never combined, and it keeps the
# folder in git when there are no entries.
GUIDANCE = "README.md"


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def current_version(root: Path) -> str:
    """The version, read from all 5 files. Aborts if they disagree (drift)."""
    found: dict[str, str] = {}
    for rel, pat in VERSION_FILES.items():
        m = re.search(pat, (root / rel).read_text(encoding="utf-8"))
        if not m:
            sys.exit(f"cut_version: no version field in {rel}")
        found[rel] = m.group(1)
    uniq = set(found.values())
    if len(uniq) != 1:
        sys.exit(f"cut_version: version drift across files: {found}")
    return uniq.pop()


def next_version(current: str, bump: str) -> str:
    """Increment `current` by `bump` (patch|minor|major), or pass an explicit X.Y.Z."""
    # No leading zeros: `04.5.0` would be another tag for 4.5.0.
    if re.fullmatch(r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}", bump):
        return bump
    try:
        major, minor, patch = (int(x) for x in current.split("."))
    except ValueError:
        sys.exit(f"cut_version: current version '{current}' is not X.Y.Z")
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    if bump == "patch":
        return f"{major}.{minor}.{patch + 1}"
    sys.exit(f"cut_version: unknown bump '{bump}' (use patch|minor|major or X.Y.Z)")


def bump_files(root: Path, old: str, new: str) -> None:
    """Rewrite the version in all 5 files (exactly one substitution each)."""
    o = re.escape(old)
    specs = [
        ("pyproject.toml",                  rf'(?m)^version = "{o}"',  f'version = "{new}"'),
        ("tcw/__init__.py",                 rf'__version__ = "{o}"',   f'__version__ = "{new}"'),
        (".claude-plugin/plugin.json",      rf'"version": "{o}"',      f'"version": "{new}"'),
        (".claude-plugin/marketplace.json", rf'"version": "{o}"',      f'"version": "{new}"'),
        (".codex-plugin/plugin.json",       rf'"version": "{o}"',      f'"version": "{new}"'),
    ]
    for rel, pat, repl in specs:
        p = root / rel
        text, n = re.subn(pat, repl, p.read_text(encoding="utf-8"), count=1)
        if n != 1:
            sys.exit(f"cut_version: {rel}: expected exactly 1 match for {old}, found {n}")
        p.write_text(text, encoding="utf-8", newline="\n")


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True)


def release_tags(version: str) -> list[str]:
    """The tags a release's commit gets, the one that publishes it first."""
    return [f"v{version}", f"{PLUGIN_TAG}{version}"]


def _present(root: Path, *tags: str) -> list[str]:
    """Those of `tags` that are here. Local tags only: no network."""
    return subprocess.run(["git", "-C", str(root), "tag", "--list", *tags],
                          capture_output=True, text=True, check=True).stdout.split()


#: How long each question of `release_notices` may take, in seconds.
ASK_SECONDS = 10
#: A tag younger than this may still be on its way to PyPI, in seconds.
PUBLISHING = 3600
#: How many of the newest pushed version tags are looked up on PyPI.
RECENT_TAGS = 10


def _ask(root: Path, *argv: str) -> str:
    """What a program prints, for a question to another machine. `OSError`
    with one line of reason when it cannot be asked."""
    try:
        ran = subprocess.run(argv, cwd=root, capture_output=True, text=True,
                             timeout=ASK_SECONDS, stdin=subprocess.DEVNULL,
                             env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except FileNotFoundError:
        raise OSError(f"`{argv[0]}` is not installed") from None
    except subprocess.TimeoutExpired:
        raise OSError(f"`{argv[0]}` gave no answer in {ASK_SECONDS} seconds") from None
    if ran.returncode != 0:
        lines = ran.stderr.strip().splitlines()
        raise OSError(lines[0] if lines else f"`{argv[0]}` exited {ran.returncode}")
    return ran.stdout


def last_run(root: Path) -> dict | None:
    """The last finished run of the test workflow on `main`, or None."""
    runs = json.loads(_ask(root, "gh", "run", "list", "--workflow", "test.yml",
                           "--branch", "main", "--status", "completed", "--limit", "1",
                           "--json", "conclusion,headSha,url"))
    return runs[0] if runs else None


def pushed_tags(root: Path) -> list[str]:
    """The newest version tags `origin` has, newest first. A tag that is only
    here was never sent to be published, so it is not one that failed to be."""
    names = re.findall(r"refs/tags/(v[0-9]+\.[0-9]+\.[0-9]+)$",
                       _ask(root, "git", "ls-remote", "--tags", "origin", "v*"), re.M)
    return sorted(set(names), key=lambda n: [int(p) for p in n[1:].split(".")],
                  reverse=True)[:RECENT_TAGS]


def released(root: Path) -> set[str]:
    """The versions PyPI lists for the project `pyproject.toml` names."""
    name = re.search(r'(?m)^name = "([^"]+)"',
                     (root / "pyproject.toml").read_text(encoding="utf-8")).group(1)
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/json",
                                timeout=ASK_SECONDS) as answer:
        return set(json.load(answer)["releases"])


def _age(root: Path, tag: str) -> float | None:
    """How long ago `tag` was made, in seconds; None when it is not here."""
    made = subprocess.run(["git", "-C", str(root), "for-each-ref",
                           "--format=%(creatordate:unix)", f"refs/tags/{tag}"],
                          capture_output=True, text=True).stdout.strip()
    return time.time() - int(made) if made else None


def _why(error: Exception) -> str:
    """The reason a question went unanswered, in one line."""
    if isinstance(error, (OSError, ValueError)):
        return str(error)
    return f"the answer could not be read ({type(error).__name__})"


def release_notices(root: Path) -> list[str]:
    """What the person about to release should know, one line each (TCW-21).
    A question that cannot be asked is said too: silence reads as all well.
    Every exception is caught, whatever its kind: these inform, and a reply
    that breaks off or has another shape must not stop a release."""
    notices = []
    try:
        run = last_run(root)
        if run is None:
            notices.append("CI on main was not checked: no finished run was found")
        elif run["conclusion"] != "success":
            notices.append(f"the last finished CI run on main ended in "
                           f"{run['conclusion']}, at {run['headSha'][:9]}: {run['url']}")
    except Exception as error:
        notices.append(f"CI on main was not checked: {_why(error)}")
    try:
        have = released(root)
        missing = [tag for tag in pushed_tags(root) if tag[1:] not in have]
        young = [t for t in missing if (age := _age(root, t)) is not None
                 and age < PUBLISHING]
        old = [t for t in missing if t not in young]
        if old:
            notices.append(f"pushed, and not on PyPI: {', '.join(old)}")
        if young:
            notices.append(f"not on PyPI yet, and tagged less than an hour ago, so "
                           f"perhaps still being published: {', '.join(young)}")
    except Exception as error:
        notices.append(f"the version tags were not checked against PyPI: {_why(error)}")
    return notices


def combine(texts: list[str], order: tuple[str, ...] = ()) -> str:
    """Combine entry files into one body, merging `## ` sections by heading.

    Each text splits into a leading block (anything before its first `## ` line)
    and `## ` sections, each running to the next `## ` line, so a `###` heading
    stays with the section above it. Sections with the same heading merge, their
    bodies joined in the order given; a heading nothing gives content to is
    dropped rather than shipped bare. Headings in `order` lead, in that order;
    the rest follow in the order they first appear. Leading blocks come first."""
    leading: list[str] = []
    sections: dict[str, list[str]] = {}
    for text in texts:
        heading, lines = None, []
        for line in text.splitlines() + ["## "]:          # sentinel flushes the last part
            if line.startswith("## "):
                part = "\n".join(lines).strip()
                if heading is None:
                    if part:
                        leading.append(part)
                elif part:
                    sections.setdefault(heading, []).append(part)
                heading, lines = line[3:].strip(), []
            else:
                lines.append(line)
    ordered = [h for h in order if h in sections] + [h for h in sections if h not in order]
    blocks = leading + ["\n\n".join([f"## {h}", *sections[h]]) for h in ordered]
    return "\n\n".join(blocks)


def combine_upcoming(root: Path, version: str) -> list[str]:
    """Write each folder's entries to `v{version}.md` beside it and `git rm` them.

    Returns the written paths, to stage. The shipped file is titled `# v{version}`
    and carries none of the folder's README.md, which is addressed to whoever
    writes an entry rather than to whoever reads the release."""
    written = []
    for rel, order in UPCOMING.items():
        folder = root / rel
        entries = sorted(p for p in folder.glob("*.md") if p.name != GUIDANCE)
        skipped = sorted(p for p in folder.iterdir()
                         if p.name != GUIDANCE and p not in entries)
        for p in skipped:
            # Left in place, not lost — but an entry saved as `.txt` or in a
            # subfolder would otherwise miss the release without a word.
            print(f"cut_version: not combined, left in place: {p.relative_to(root).as_posix()}",
                  file=sys.stderr)
        body = combine([p.read_text(encoding="utf-8") for p in entries], order)
        dst = folder.parent / f"v{version}.md"
        dst.write_text(f"# v{version}\n" + (f"\n{body}\n" if body else ""),
                       encoding="utf-8", newline="\n")
        written.append(str(dst.relative_to(root)))
        if entries:
            # `-f` takes a file with uncommitted edits and `--ignore-unmatch` one
            # never added, so the release carries entries as they are on disk
            # (as `git mv` of an edited `upcoming.md` did) instead of failing
            # after the version files were already rewritten.
            _git(root, "rm", "-q", "-f", "--ignore-unmatch", "--", *(str(p) for p in entries))
            for p in entries:
                p.unlink(missing_ok=True)
    return written


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    ap = argparse.ArgumentParser(description="Cut a new tcw version.")
    ap.add_argument("bump", nargs="?", help="patch | minor | major | explicit X.Y.Z")
    ap.add_argument("--check", action="store_true",
                    help="change nothing: say whether CI is red on main, and which "
                         "pushed version tags are not on PyPI")
    args = ap.parse_args(argv)
    if args.check == (args.bump is not None):
        ap.error("give either a version to cut or --check")

    root = root or repo_root()
    if args.check:
        for line in release_notices(root) or ["nothing to report"]:
            print(line)
        return 0
    old = current_version(root)
    tagged = _present(root, f"v{old}")
    if args.bump in ("patch", "minor", "major") and not tagged:
        # A bump from a version never released would skip that version.
        sys.exit(f"cut_version: v{old} has no tag yet; cut it with "
                 f"'python scripts/cut_version.py {old}'")
    new = next_version(old, args.bump)
    if new == old and tagged:
        sys.exit(f"cut_version: v{old} is already tagged")
    if there := _present(root, *release_tags(new)):
        # Before anything is touched: git would refuse it after the commit.
        sys.exit(f"cut_version: there is a tag {' and '.join(there)} already")

    missing = [rel for rel in UPCOMING if not (root / rel).is_dir()]
    if missing:
        # Checked before anything is touched: a cut without its entries would
        # ship empty notes under a real version number.
        sys.exit(f"cut_version: no entry folder at {', '.join(missing)}")

    for line in release_notices(root):
        print(f"notice: {line}")

    if new != old:   # else the files already hold the version, as on a new major's branch
        bump_files(root, old, new)
    combined = combine_upcoming(root, new)
    _git(root, "add", "--", *VERSION_FILES.keys(), *combined)
    _git(root, "commit", "-qm", f"chore(release): cut v{new}")  # picks up the staged removals too
    for tag in release_tags(new):
        _git(root, "tag", tag)
    was = "the version files already held it" if new == old else f"was v{old}"
    # By name, not `--tags`: GitHub starts no workflow, so publishes nothing, when
    # more than three tags arrive at once.
    print(f"cut v{new} ({was}). Push with: git push --atomic origin main "
          f"{' '.join(release_tags(new))}")
    print("Before the push, `python scripts/cut_version.py --check` says whether CI is "
          "red on main")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
