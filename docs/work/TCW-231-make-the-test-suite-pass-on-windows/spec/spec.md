# Spec — Make the test suite pass on Windows

## Capability changes

None. This item changes tests and their helpers only. The TCW bugs that
its triage found are fixed under their own items:

- TCW-229: path text;
- TCW-233: the shell hooks run in;
- TCW-234: seven smaller bugs;
- TCW-232: the plugin's upgrade check.

## Reproduction

On Windows 11, Python 3.12, from Git Bash, `pytest -n 10` at
`fix/windows-sweep` (`e2e36fd4`) gives `250 failed`. Three triage agents
sorted them by file group (scripts, stores, work and serve). Every failure
was given a cause, and each fix was verified in a scratch copy:

- scripts: 85 of 85 passed;
- stores: 1982 passed and 62 skipped in its files;
- work and serve: 57 passed and 11 skipped of 68.

## Problem

The tests assume POSIX in these ways (the triage's tables have each test):

1. **They run POSIX programs directly.**
   - `.sh` scripts and `/bin/sh`, `/bin/bash`;
   - a bare `bash`, which on Windows is WSL's;
   - the extensionless stand-in `git`, which `CreateProcess` never finds,
     so the real git runs.
2. **They set `HOME` only.** On Windows, `Path.home()` and `expanduser`
   read `USERPROFILE`.
3. **They write text with `write_text`.** That gives CRLF on Windows, so
   digests and bytes differ from what TCW writes with `newline=""`. One
   test writes in cp1252.
4. **They compare native path strings** with `a/b`, or split a line at
   `:`, which a drive letter breaks.
5. **They remove a git repository with `shutil.rmtree`.** That fails on
   the read-only `.git/objects` files.
6. **They use what Windows lacks:**
   - `preexec_fn`, `SIGALRM`, `pgrep`, SIGINT to one child;
   - `chmod` to deny listing, writing or deleting;
   - an exact mode such as `0o600`;
   - `*` in a file name;
   - env names that differ only by case;
   - `select` on a pipe;
   - a socket as standard input.
7. **They write hook commands with unquoted Windows paths.** Under TCW-233
   these run in `sh`.

## Goals

1. Every test passes on Windows, or is skipped there with a reason that
   names what Windows lacks.
2. On macOS and Linux every test checks what it checked before. A change
   to a test there is either the same text (`as_posix()` on a POSIX path)
   or a helper that returns today's value off Windows.
3. Shared helpers, in place of the same fix in many files:
   - `tests/_gitbash.py`: Git's `bash` and `sh`, a path for them, a script
     run through them, and a file's mode as git records it;
   - `tests/shell_support.py`: `sh_path(p)`, a path quoted for a hook;
   - `tests/removal.py`: `remove_tree`, which clears read-only files;
   - `tests/provision_support.py`: the stand-in `git` on Windows is a
     `git.exe` launcher (setuptools' `cli-64.exe`) beside a Python port of
     the script.
4. S-12's known gap about the suite on Windows is updated. What remains
   is that CI does not run it (TCW-207).

## Non-goals

- The CI job (TCW-207).
- A skip that hides a TCW bug. Each skip's reason is a fact about Windows,
  and is listed in the implement round.

## Design

Apply the three triage patches. Then:

- Merge their helpers: `sh_path` lives in one place.
- Drop the hunks that TCW-229, TCW-233 or TCW-234 already made in product
  code.
- Run the full suite on Windows.

The stand-in `git`'s Windows form is a `git.exe` copied from setuptools'
launcher, with `git-script.py` beside it. Its first line names
`sys.executable`; the launcher runs that interpreter on the script and
passes argv through unchanged. On POSIX the stand-in stays the sh script
it is today.

## Abstraction litmus test

No operation is added or changed: only tests change.

## Use cases

**S-12 (Operating system).** The known gap "on Windows about 250 of its
tests fail" becomes "the suite passes on Windows, but CI does not run it
(TCW-207)". No architecture's behaviour changes.

## Acceptance criteria

1. On Windows, `pytest -n 10` gives `0 failed`. Every skip that only
   Windows takes names its reason.
2. Each skip that only Windows takes is listed in the implement round,
   with its reason.
3. On macOS, the full suite gives no new failure and no new skip. The Mac
   session runs it, since CI does not run branches.
4. S-12's known gap is updated.

## Risks

- The setuptools launcher is an implementation detail of setuptools. If
  a later setuptools drops `cli-64.exe`, the stand-in fails loudly: it
  names the missing file, rather than letting the real git run.
- Tests that run a second time in parallel on Windows can collide on file
  handles. The suite is run twice to check that it is stable.
