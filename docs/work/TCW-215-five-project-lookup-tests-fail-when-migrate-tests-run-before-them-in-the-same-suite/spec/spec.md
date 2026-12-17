# Spec — Five project-lookup tests fail when migrate tests run before them in the same suite

## Capability changes

None. No command changes what it does when run as `tcw ...`; the fix changes
what a library caller of `tcw migrate`'s check is left with afterwards, which
no capability describes.

## Reproduction

Verified at `4d0d4ca54` in a worktree with its own virtual environment:

```sh
pytest -q -p no:cacheprovider tests/migrate/test_stale_progress_advice.py tests/test_project_lookup.py
# 5 failed, 80 passed
pytest -q -p no:cacheprovider tests/test_project_lookup.py
# 55 passed
```

Any one of seven tests in `tests/migrate/test_stale_progress_advice.py` is
enough on its own (for example
`test_ac7_nothing_edited_is_said_as_before`), and so is the whole of
`tests/migrate/` (stopping at the first failure:
`1 failed, 495 passed`). The five that fail are:

- `test_the_personal_manifest_decides_before_the_shared_one`
- `test_a_descendants_manifest_and_the_own_one_first`
- `test_two_matches_and_an_entry_settles_them`
- `test_unreadable_candidates_are_not_matches`
- `test_the_search_never_reads_inside_a_protected_folder_next_to_it`

Each opens the project registry, changes a file or a setting, opens the
registry again and expects the new answer. It gets the old one: for the
first, after `TCW_NO_PERSONAL_CONFIG=1` the second lookup still returns the
personal manifest's folder (`tests/test_project_lookup.py:338`).

## Problem

The registry is cached for the length of one command. `tcw.config.begin_command`
(`tcw/config.py:1468-1479`) starts one and `end_command` (`tcw/config.py:1482-1488`)
ends it; between them `tcw.store.project._OPEN` is a dictionary and
`FsProjectRegistry.open` hands out the same registry for the same root
(`tcw/store/project.py:930-948`). Outside a command `_OPEN` is None and every
`open` reads afresh — the module's own comment says so
(`tcw/store/project.py:62-65`: "None outside a command, so a library caller
and a test always read afresh").

`tcw.migrate.execute.check_after` (`tcw/migrate/execute.py:520-536`) drops what
the command had read by calling `layered.end_command()` then
`layered.begin_command()`, unconditionally. Run under `tcw migrate`, the CLI's
`_dispatch` ends the command afterwards in its `finally`
(`tcw/cli.py:739`, `782`), so nothing is left behind. Called as a library —
`tcw.migrate.cli.run` or `apply_plan` straight from Python, as the
`run` fixture in `tests/migrate/test_migrate_execute.py:76-87` does — there is
no command around it, so `check_after` *starts* one and nobody ends it. From
then on, for the rest of the process, every `FsProjectRegistry.open` of the
same root returns the first registry made, and `tcw.config`'s configuration
cache (`_EFFECTIVE`) and per-command state stay open too.

The migrate tests that reach `check_after` this way are the ones that finish a
run (`tests/migrate/test_stale_progress_advice.py`, and others under
`tests/migrate/`). The lookup tests run after them then see the cache.

The normal suite order runs `tests/migrate/` before `tests/test_project_lookup.py`
too, but CI stays green because, by luck of order, a test between them ends
the leaked command: every in-process `tcw.cli.main` call ends with
`end_command()` (`tcw/cli.py:782`), which closes whatever was open.

**The sweep.** The same kind of defect — state that outlives the test that
made it — was looked for across the whole suite, not only these two files:

- every caller of `begin_command` in `tcw/` and `tests/`
  (`tcw/cli.py:739`, `tcw/migrate/execute.py:536`, `tcw/config.py`,
  `tests/test_config_command_state.py`, `tests/test_locate.py`,
  `tests/test_project_lookup.py:626`, `tests/work/jira/test_kept_search.py`):
  only `check_after` starts a command without ending it;
- the module-level caches in `tcw/` (`_ANCHOR_CACHE`, `_REPOSITORY_CACHE`,
  `_CHECKOUT_CACHE` in `tcw/store/project.py:55-60`; `lru_cache` on
  `tcw/work/hooks.py:62` and `tcw/work/resolve.py:41`;
  `tcw/stdin.py:172`): each is keyed by a path, or holds a fact that does not
  change during a run (where `sh` is, TCW's shipped text), by design, and the
  suite's paths are unique per test;
- the whole suite, run once with a temporary check after every test that no
  command was left open (the result is recorded in the plan and the
  implement round).

## Goals

1. `check_after` leaves the command state as it found it: a command that was
   open stays open (freshly started, as today); none open stays none open.
2. The suite fails, naming the test, whenever a test leaves a command open,
   so the next leak is caught where it is made rather than five files later.
3. The reproduction above passes.

## Non-goals

- Changing what is cached during a command, or the process-lifetime caches.
- Running the suite in a random order in CI (a plugin such as
  `pytest-randomly`). The guard in goal 2 catches this family without it.
- `tcw serve`'s handling of commands (`tcw/cli.py:425-435`); migrate is never
  run under it.

## Design

1. **`check_after`.** Before dropping the command's reads, note whether a
   command is open (`tcw.config.command_state()` is None outside one,
   `tcw/config.py:1491-1494`). Then end and begin as today, so the check
   reads the files as just written. If no command was open on entry, end the
   one it began before returning, on every path out of the function,
   exceptions included.
2. **The suite guard.** An autouse fixture in `tests/conftest.py` checks,
   after each test, whether a command is still open (`command_state()` or
   `tcw.store.project._OPEN`). If one is, it ends it, so the next test starts
   clean, and fails the test that left it with a message saying what was
   left open.

## Abstraction litmus test

No new operation, and no change to any operation a backend implements.
`check_after` is part of `tcw migrate`, which reads and rewrites the
project's own files; the command span is process state, not a backend fact.

## Use cases

- **S-6 Unattended and automated runs.** A program that drives `tcw migrate`
  as a library (rather than as a command) no longer keeps stale registries
  for the rest of its process.
- **S-9 Upgrades.** `tcw migrate` run as a command behaves as before: the
  command was open, so it is restarted and later ended by the CLI.
- UC-1 to UC-8: not affected. Nothing about where projects are looked for or
  what is read changes; only how long one read is kept by a library caller.

Checklist: 1 no change to where it looks; 2 touches nothing new; 3 no new
cross-project reads; 4 no backend involved; 5 no person assumed; 6 no
harness feature; 7 the restart happens before anything is read, and the end
is in a `finally`; 8 costs a UC-1 project nothing; 9 no file format or key;
10 tested in-process, which is the setup the defect lives in.

## Acceptance criteria

1. `pytest -q tests/migrate/test_stale_progress_advice.py tests/test_project_lookup.py`
   passes (all 85).
2. `pytest -q tests/migrate/ tests/test_project_lookup.py` passes.
3. A test calls `check_after` with no command open and asserts
   `tcw.config.command_state()` is None afterwards; another calls it inside a
   command and asserts a command is still open afterwards, with state that is
   a new dictionary (the reads were dropped).
4. With `check_after` changed back to its current body, the guard fails the
   migrate tests that reach it with its message (checked by hand once, and
   recorded in the implement round).
5. The full suite, run as CI runs it (bare `pytest`), passes with the guard
   in place.

### Coverage

Design's two numbered parts against the criteria. Test names are those the
plan commits to.

| #   | Design 1 (`check_after`)                                                            | Design 2 (the guard)                                                       |
| --- | ----------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| 1   | the five tests in `tests/test_project_lookup.py` after `test_stale_progress_advice` | guard runs after each of the 85 and finds nothing                          |
| 2   | the same, after all of `tests/migrate/`                                             | the same, after all of `tests/migrate/`                                    |
| 3   | `test_check_after_leaves_no_command_open`, `test_check_after_keeps_a_command_open`, `test_check_after_that_raises_leaves_no_command_open` (added at review) | n/a: those tests call `check_after` directly; the guard is criterion 4's   |
| 4   | the mutation: `check_after`'s old body                                              | the guard's failure message on the migrate tests (recorded by hand)        |
| 5   | full suite                                                                          | full suite                                                                 |

## Risks

- **The guard finds other leaks.** Then they are fixed in this item, or, if
  large, the guard is written to name them and a new item filed. The sweep
  run tells which before implementation starts.
- **Merge with TCW-235.** That item changes `tcw/migrate/execute.py`'s
  put-back advice (around line 247); this one changes `check_after` (around
  line 520). Separate functions; a textual conflict is unlikely.
