# CLI acceptance scenarios

Black-box tests that drive the **installed `tcw` binary** through a shell, in a
throwaway git repo, and assert on exit codes, stdout, stderr, and the resulting
tree.

## Why these exist alongside `tests/test_*.py`

The pytest suite is in-process: it imports `tcw.*`, calls functions, and reads
return values. That is the right shape for logic, and it is where the detailed
coverage lives. It cannot see:

| Gap                         | What only a shell test catches                                                                                                                                                   |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Packaging**               | A module that imports fine from the source tree but is missing from the wheel, or a data file (`prompts/`, `templates/`, web assets) not declared in `pyproject.toml`.           |
| **Console-script wiring**   | `argparse` subparser registration, `--help` text, and the `tcw` entry point itself. An in-process test calling `main([...])` bypasses the installed script.                      |
| **Exit codes**              | The suite mostly asserts on return values or raised exceptions. A shell caller sees only `$?`, and CI gates on it.                                                               |
| **Stream discipline**       | Which of stdout/stderr a message lands on. `tcw work new` prints a slug to stdout _so it can be captured_; a warning leaking into that stream corrupts `SLUG=$(tcw work new …)`. |
| **Real process boundaries** | Inherited file descriptors, signals, environment inheritance, concurrent invocations, `git` running the repo's own hooks.                                                        |
| **Composability**           | The thing an agent or a CI job actually does: pipe one command's output into the next.                                                                                           |

These scenarios are **not** a second copy of the unit tests. Where a behaviour is
already pinned in-process, the scenario asserts the _externally observable_
contract only — the exit code and the stream — and leaves the internals alone.

## Conventions every script follows

1. **All state in a temp dir.** `mktemp -d`, removed by an `EXIT` trap. Nothing
   is written inside this repository, and no scenario depends on this
   repository's own `docs/work/` tree.
2. **Outside git unless the scenario tests a git read.** TCW 3.0 changes no git
   state, so a scenario runs in a plain temp dir. One that tests a git read
   runs `git init` with `user.email`/`user.name` set locally, and forces
   `commit.gpgsign=false` and `init.defaultBranch=main` so a developer's global
   git config cannot change the result.
3. **Timeout every invocation.** A hang is a failure, not a stalled suite. No
   `tcw` call runs unbounded.
4. **`stdin` is explicit.** Every call redirects `</dev/null` unless the scenario
   is specifically about piped input. A script that inherits the terminal's stdin
   cannot test stdin behaviour.
5. **Assert the negative too.** A scenario that only checks the happy path passes
   against a `tcw` that ignores its arguments. Each asserts at least one refusal:
   a bad input, an illegal transition, or an absent file.
6. **No network, ever.** Scenarios across connected projects use sibling
   directories on disk.

## Layout

```
tests/cli/
  README.md          this file
  scenarios/*.md     one document per area — reviewed before any script exists
  lib.sh             shared harness (to be written with the scripts)
  NN-<area>.sh       one script per scenario document
  run-all.sh         runs every scenario, reports a summary
```

## Cross-cutting assertions every script owes

Two contracts are easy to leave implicit and are worth asserting wherever they
apply, rather than in a scenario of their own:

- **`path`-style commands emit exactly one absolute path and a newline on
  stdout, and nothing on stderr.** `tcw work path`, `tcw taxonomy path` and
  `tcw capabilities path` are all consumed as `$(…)`. "Prints a directory that
  exists" is a weaker claim than the one callers actually depend on.
- **Stream discipline.** Any command whose stdout is captured must keep progress
  and warnings on stderr. Assert stdout exactly, not with `grep`.

## What is here, and why only two

TCW 3.0 (TCW-73) kept two of the fourteen scenarios written for 2.x:

- **`06-stdin-and-process-boundaries.md`**: a held-open pipe cannot be
  reproduced inside one Python process, so nothing in pytest replaces it.
- **`13-release-integrity.md`**: it tests the installed wheel and sdist, which
  every in-process test bypasses.

The other twelve described commands 3.0 removed (`<axis> init`, `stage gate`,
`scaffold`, `reconcile`, the worktree merge-back, the 2.x stage transitions) or
behaviour that `tests/test_cli_contract.py` now holds for every command, run
as a subprocess: the stdout of each command, the files it names on stderr, its
exit codes, and its behaviour outside a project. The web viewer's scenario
goes with TCW-77, which rewrites the viewer.

## Status

Scenarios are written and **reviewed**. Codex's pass found seven blocking
specification errors, three tautological assertions, three ways a script could
damage the developer's machine, and one product gap that made two scenarios
unimplementable as written; all were verified against the source or a scratch
project before being accepted, and all are folded in. A local-model pass is
outstanding.

**No scripts exist yet** — that is deliberate. The scenarios are the
specification, and an error here becomes a wrong script.
