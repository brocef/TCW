# Spec — Keep the stage prompt guard from setting off the macOS developer tools prompt

## Capability changes

- **changed:** `tcw.capabilities/plugin/refuse-a-shortened-stage-prompt`. Its
  description gains one sentence: on a Mac, the hook does not run Apple's
  stand-in `python3` unless the developer tools it would hand over to hold a
  Python, so it never opens the dialog offering to install them.

No capability is added or removed, and no taxonomy term changes.

## Reproduction

Not reproduced, and it cannot be on this machine: it needs a Mac without
Xcode and without the Command Line Tools, and this Mac has Xcode installed.
Uninstalling them, or running `xcode-select --install` or `--reset`, is not
allowed. What was checked instead, on macOS 27.2.1:

- `/usr/bin/python3` is not a Python. `otool -L` shows it linked against
  `/usr/lib/libxcselect.dylib`; it has 78 hard links and is the same file as
  `/usr/bin/git`; its embedded bundle identifier is
  `com.apple.dt.xcode_select.tool-shim-public`. It is one of xcode-select's
  "developer tool shims": a small program that runs the tool of the same name
  inside the *active developer directory* (the folder `xcode-select` points
  at: an Xcode's `Contents/Developer` folder, or
  `/Library/Developer/CommandLineTools`).
- `man xcode-select` (this Mac): after a developer directory is set, "all of
  the xcode-select provided developer tool shims ... will automatically invoke
  the version of the tool inside the selected developer directory"; the
  `DEVELOPER_DIR` environment variable overrides the system-wide choice, and
  may name either the `Contents/Developer` folder or the Xcode application
  folder itself; `--install` "opens a user interface dialog to request
  automatic installation of the command line developer tools". `-p` only
  prints.
- Apple's developer forums
  ([thread 704099](https://developer.apple.com/forums/thread/704099)) say
  macOS has shipped no Python of its own since 12.3, and that running
  `python3` — or a script whose first line names it — on a Mac without the
  developer tools brings up the dialog offering to install the Command Line
  Tools. Python's own macOS guide
  ([docs.python.org, "Using Python on macOS"](https://docs.python.org/3/using/mac.html))
  describes `/usr/bin/python3` as Apple's, provided for its development tools.
- `strings /usr/bin/xcode-select` holds the messages "install requested for
  command line developer tools" and "no developer tools were found, and no
  install could be requested (perhaps no UI is present)": the install request
  is a dialog where a user interface is present.
- `xcode-select -p` exits 0 and prints `/Applications/Xcode.app/Contents/Developer`
  here; ten runs took 0.021 s in all, about 2 ms each.
- **`xcode-select -p` does not check that the folder exists.**
  `DEVELOPER_DIR=/nonexistent/dir xcode-select -p` printed `/nonexistent/dir`
  and exited 0. Its exit status alone therefore cannot tell a working
  developer directory from a missing one; the folder's contents must be
  looked at.
- The active developer directory here holds `usr/bin/python3`, and so does
  `/Library/Developer/CommandLineTools/usr/bin/python3`: both the Command Line
  Tools and Xcode ship the Python the stand-in hands over to.

So the defect stands as the request describes it, taken from Apple's manual
page and the two sources above rather than from a run on an affected Mac.

## Problem

`scripts/stage_prompt_guard.sh` is the plugin's `PreToolUse` hook on every
Bash call (`hooks/hooks.json:19`). When the input mentions `stage prompt`
(`scripts/stage_prompt_guard.sh:17-20`), it tries, in order, the Python named
on the first line of the installed `tcw`, then `python3`, `python` and `py`
(`scripts/stage_prompt_guard.sh:39`). For each one found on the hook's PATH
(`:41`) it runs `"$cand" -c ''` to see whether it works (`:42`).

On a Mac, `python3` on the default PATH is `/usr/bin/python3`, the stand-in
described above. When `tcw`'s own Python is not found first — `tcw` is not on
the hook's PATH, or its first line is not an absolute path to a Python
(`:28-37`) — the probe at `:42` runs the stand-in. On a Mac without the
developer tools, that can open the install dialog in front of the user, in
the middle of a session, for a reason they cannot see. The same applies if
`tcw`'s own first line names `/usr/bin/python3` and the developer tools have
since been removed.

## Goals

1. On a Mac, the wrapper never runs the stand-in `python3` (by any route: as
   `tcw`'s own Python or as the `python3` fallback) unless the active
   developer directory holds an executable `python3`.
2. Where the developer tools are present, the stand-in is still used, so the
   guard stays on for a Mac whose only Python is Apple's.
3. A real Python anywhere else on PATH (Homebrew, python.org, a version
   manager, a virtual environment) is used exactly as today.
4. On Linux and Windows nothing changes: no new command runs, and the
   candidate order and checks are the same.
5. An input that does not mention `stage prompt` still exits before any of
   this, starting nothing.
6. Every path still ends in exit 0, and a call is never refused because of
   this check: at worst the guard quietly does nothing.

## Non-goals

- Finding `tcw`'s Python another way (the request's second suggestion). The
  stand-in check covers every route that reaches the stand-in, so a second
  way to find `tcw` adds nothing to this defect.
- Changing `scripts/session_bootstrap.sh`. It never runs a bare `python3`: it
  runs only the interpreter named on `tcw`'s first line
  (`scripts/session_bootstrap.sh:31-44`, `:107-109`) and `pipx`. If that
  first line names the stand-in on a Mac whose developer tools were removed,
  `tcw` itself no longer runs, which is a broken install rather than a hook
  that surprises the user; it is left alone.
- Changing `scripts/remote_session_setup.sh`, which runs only in a remote
  Linux container or when a contributor runs it by hand with `--force`.
- Dropping the `python3` fallback on macOS (the request's rejected
  alternative), or any change to what the guard refuses or allows.

## Design

The sweep for the same defect was repository-wide: `git grep` over `scripts/`,
`hooks/` and `skills/` for `python3`, `command -v python` and `py -c`. The two
other shell scripts that start a Python are the ones under Non-goals, for the
reasons given there; the remaining hits are documentation and a first line
(`#!/usr/bin/env python3`) of scripts a person runs by hand.

In `scripts/stage_prompt_guard.sh`, before the probe of each candidate:

1. Find the candidate's path with `command -v`.
2. **Recognize the stand-in by where it sits:** a candidate in the same folder
   as `xcode-select` (found with `command -v xcode-select`). On a Mac both are
   in `/usr/bin`, which System Integrity Protection keeps as Apple ships it, so
   every Python there is a shim. No other system has an `xcode-select`, so on
   Linux and Windows the check stops at that lookup, which is a shell built-in
   and starts nothing. Recognizing it this way, rather than by the literal
   path `/usr/bin/python3`, also lets the tests stand in a fake
   `xcode-select` next to a fake `python3`.
3. For the stand-in only, ask `xcode-select -p` for the active developer
   directory, and treat the stand-in as usable only when that folder holds an
   executable `usr/bin/python3`, or, for a `DEVELOPER_DIR` that names the
   Xcode application itself, `Contents/Developer/usr/bin/python3`. If
   `xcode-select -p` fails, or neither file is there, skip the candidate and
   go on to the next one, as for a Python that does not run.

The check looks at the folder because `xcode-select -p` reports a directory
that does not exist with exit status 0 (see Reproduction). `xcode-select -p`
only prints; it costs about 2 ms and runs only for a stand-in candidate, only
after the input has matched `stage prompt`.

## Abstraction litmus test

No new operation. The change is inside a Claude Code hook script that reads no
work item, stage, request or comment, and touches no backend.

## Use cases

- **S-2 Which agent harness.** The hook is a Claude Code convenience; Codex
  and Pi never run it. Nothing required moves into it. Unchanged.
- **S-12 Operating system.** This is where the change lives. macOS: the
  stand-in is run only when the developer tools hold a Python. Linux and
  Windows (Git Bash, where the Windows session verified the wrapper): no
  `xcode-select` exists, so behaviour is unchanged. S-12 gains a requirement
  line saying the hook never opens a system dialog.
- **UC-1 to UC-8:** none. The hook reads no project, store or configuration,
  so no architecture is affected.

Checklist: (1) it looks for a Python on the hook's PATH and nothing else;
(2) it touches nothing; (3) it reads no project; (4) no backend; (5) a person
may be present, which is why a dialog matters, and the fix removes the dialog;
(6) Claude-only by design and optional, per S-2; (7) a stop halfway leaves the
call allowed, as today; (8) a single project pays nothing beyond one built-in
lookup per candidate on a matching input, and about 2 ms on a Mac whose first
working candidate is the stand-in; (9) no file format or key changes; (10) the
tests model the Mac by placing a fake `xcode-select` beside a fake `python3`
on a PATH of stubs, which is the setup the check reads.

## Acceptance criteria

Each is checked by a test in `tests/test_stage_prompt_guard.py` that builds a
PATH of stub commands, in the way the existing
`test_the_wrapper_skips_a_python_that_does_not_run` does, and is skipped on
Windows for the same reason (it builds a PATH of symlinks). "The stand-in"
below is a stub `python3` placed in the same folder as a stub `xcode-select`;
when run, it writes a marker file (standing for the dialog) and exits 1.

1. **No developer directory.** With the stub `xcode-select -p` failing (exit
   2), the stand-in is never run (no marker file), and the call is refused
   using a real Python later on PATH.
2. **A developer directory with no Python in it.** With `xcode-select -p`
   printing an existing folder that holds no `usr/bin/python3` (also the shape
   of a `DEVELOPER_DIR` naming a folder that is gone), the stand-in is never
   run, and the call is refused using a real Python later on PATH.
3. **`tcw`'s own Python is the stand-in.** With a `tcw` on PATH whose first
   line names the stand-in, and no developer tools, the stand-in is never run,
   and the call is refused using a real Python later on PATH.
4. **Developer tools present.** With `xcode-select -p` printing a folder that
   holds an executable `usr/bin/python3`, and the stand-in being a real Python
   (a link to the test's own interpreter), the stand-in is used and a
   shortening pipeline is refused. The same holds when the printed folder is
   an Xcode application folder holding `Contents/Developer/usr/bin/python3`.
5. **A Python elsewhere is untouched.** With no developer tools, a real
   `python3` in a folder other than `xcode-select`'s is used and the call is
   refused.
6. **Cheap when unrelated.** For an input that does not mention
   `stage prompt`, the stub `xcode-select` is never run (it writes its own
   marker when run) and the call is allowed.
7. **Fails open.** With no developer tools and no other Python, the call is
   allowed, with exit 0 and no output, and the stand-in is never run.
8. **Other systems unchanged.** The existing wrapper tests, which have no
   `xcode-select` on their PATH, pass unchanged.

## Risks

- **A real Python in the same folder as `xcode-select` would be skipped when
  no developer tools are set.** On a Mac that folder is `/usr/bin`, which the
  system protects, so a real Python cannot be put there; elsewhere there is no
  `xcode-select`. Accepted.
- **A link elsewhere on PATH pointing at the stand-in** (for example a
  `~/bin/python3` linking to `/usr/bin/python3`) is not recognized, because
  the check compares folders, not link targets. Following links would cost a
  `readlink` per candidate on every system. Not seen in practice; recorded
  here and not handled.
- **Apple could move the shims or the developer Python.** The check then
  skips the stand-in, turning the guard off rather than opening a dialog,
  which is the safe direction.
- **Not observed on an affected Mac.** The behaviour of the stand-in without
  developer tools rests on Apple's manual page, its forum, and Python's
  documentation, not on a run. The fix does not depend on how the stand-in
  fails, only on not running it.

## Notes

Raised by TCW-209's review, round 1, finding 8
(`docs/work/TCW-209-*/review/round-1.md:138-140`).
