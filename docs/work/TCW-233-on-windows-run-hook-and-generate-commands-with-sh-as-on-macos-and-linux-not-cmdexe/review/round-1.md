---
verdict: rejected
judges: 1
---

# Review round 1

A multi review of implement round 1, run by the Mac session (Brian, 2026-12-16: "You can do the review stage yourself with multi-reviews"), on `1cd5aeb4..6faa380b`. It drew on four sources: an adversarial-code-reviewer subagent (read-only; it ran 14 related test files on macOS, 313 passed and 7 skipped, and probed the quoting and timing by hand); Codex (`codex exec`, header `sandbox: read-only`, tree unchanged); the local model (`bllm`, two slices, each with its own contract); and the Windows session's own read-only reviewer, whose report was taken as a fourth input. Every finding below was checked against the code before it was accepted. The full suite on Windows reports 0 failures; that was not re-run here.

## What holds

- On macOS and Linux, `shell_args` returns `(command, True)`, so hooks and `generate` run exactly as before (confirmed by three reviewers and by reading).
- The current folder and relative `PATH` entries are never searched.
- The breaking change for Windows users whose hooks were written for cmd.exe is in the release note and in `docs/guide/configuration.md`.

## Findings that belong to this change

1. **`tcw/work/hooks.py` `_windows_sh` climbs up to three folders from `git.exe` without checking it is in a Git for Windows install** (Windows reviewer, confirmed by reading). With `git.exe` at `C:\tools\git.exe` or in a shim folder, the climb reaches `C:\` or `C:\ProgramData`, where any user can create `bin\sh.exe`, and that file would be run for every hook. Require a Git marker first, for example `cmd\git.exe` together with `git-bash.exe` or `usr\bin\sh.exe` under the same root.
2. **`skills/configure/references/work.md` lacks what Spec Design 3 and the implement round say both documents have** (my reviewer, confirmed with grep). It doesn't say that `$PWD` reads `/c/…` while the `TCW_*` variables hold `C:\…`, or that a Windows path in a hook is written with `/`. Only `docs/guide/configuration.md` has them.

## Low, fold in if convenient

- `_windows_sh` is cached for the life of the process (Codex). A long-running `tcw serve` started before Git was installed keeps cmd.exe until restarted. A sentence in the docstring is enough.
- `_on_path` skips a `PATH` entry written in quotes (`"C:\Program Files\Git\cmd"`), which Windows allows, and falls back to cmd.exe.
- `docs/guide/configuration.md:451` was not rewrapped.

## Needs a separate change

- A Windows test that a `generate` timeout kills what `sh` started. The kill path is `taskkill /T` on `sh.exe`, which should reach its children, but the only test through `sh` is skipped on Windows.
- A warning when hooks fall back to cmd.exe because no `sh` was found.
