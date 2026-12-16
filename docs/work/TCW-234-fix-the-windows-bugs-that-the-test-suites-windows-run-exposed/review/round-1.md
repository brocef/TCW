---
verdict: rejected
judges: 1
---

# Review round 1

A multi review of implement round 1, run by the Mac session (Brian, 2026-12-16: "You can do the review stage yourself with multi-reviews"), on `1cd5aeb4..6faa380b`. It drew on four sources: an adversarial-code-reviewer subagent (read-only; it ran 14 related test files on macOS, 313 passed and 7 skipped, and probed the quoting and timing by hand); Codex (`codex exec`, header `sandbox: read-only`, tree unchanged); the local model (`bllm`, two slices, each with its own contract); and the Windows session's own read-only reviewer, whose report was taken as a fourth input. Every finding below was checked against the code before it was accepted. The full suite on Windows reports 0 failures; that was not re-run here.

## What holds

- On macOS and Linux:
  - `_write_back` prints exactly the old text.
  - `_reader_gone` is `isinstance(error, BrokenPipeError)`.
  - The walk gives the same result for links to folders, links to files and dangling links.
  - `allow_reuse_address`, `fs.init`'s `as_posix()` and the `HOME` change give the old values.
- `_reader_gone` cannot swallow an unrelated error: on Windows it needs EINVAL and a failed zero-byte write with ERROR_NO_DATA.

## Findings that belong to this change

1. **`scripts/check_versions.sh:48`: on macOS the time allowed for `tcw --version` got shorter** (my reviewer, measured on macOS `/bin/bash` 3.2: 2.52, 2.82 and 3.02 s). `SECONDS` counts whole seconds, so `SECONDS + 3` allows 2 to 3 seconds, not the 3 seconds of the old 30 rounds. A slow cold start then loses the version warning silently, at every session start. Use `SECONDS + 4`, or keep the round counter as well.
2. **`tcw/migrate/execute.py:214-220` and `:234`: the advice now contradicts the command it prints, on Windows** (my reviewer and the Windows reviewer, confirmed by reading). `WRITTEN` still says to run the command "in a POSIX shell (on Windows, copy the text out … by hand instead)", and the docstring still says "for a POSIX shell". But on Windows the command is quoted for Command Prompt, and pasted into Git Bash it fails, because the backslashes in the interpreter's path are lost. Word the advice by system: on Windows, Command Prompt, with `&` before it in PowerShell. The test helper `written_back`'s docstring (`tests/migrate/test_stale_progress_advice.py:329`) has the same stale wording.
3. **`list2cmdline` quotes for the C runtime's argument parser, not for cmd.exe** (all four reviews). The `\"` inside the program text flips cmd's quoting, so an `&`, `|`, `<`, `>` or `^` in a recorded path ends up outside the quotes. Either escape those characters with `^` where they fall outside the quotes, or record this as a known gap in S-12 next to the PowerShell one.
4. **Goal 3 (one bad link breaks a listing) has no test that goes red without the walk fix** (Windows reviewer, confirmed in the diff). TCW-231 changed `tests/test_store_bounds.py`'s links to native separators, so with the `object_folders.py` change reverted, every link test still passes. Add a Windows test whose link target is written with `/`.
5. **The known gap for `FsTreeStore._rm` on a read-only file, which the spec promises, is missing from use-cases S-12** (Windows reviewer).

## Low, fold in if convenient

- The store-location documents don't say that `\x` and `C:/x` are now refused on macOS and Linux too: `docs/guide/linking-and-validation.md:204,319`, `docs/guide/stores.md:38` and the three configure-the-store-location records.
- `PureWindowsPath(value).drive` refuses any value whose first character is followed by `:`, not only a drive letter: `1:x`, `?:x`, `é:x`. Narrow it to an ASCII letter. (Codex also named `c:foo`. Refusing that one is intended, because the configuration file is read on every system.)
- The new `try/except` in `walk` also passes over a POSIX symlink loop (ELOOP). Say so in the comment.

## Needs a separate change

None.
