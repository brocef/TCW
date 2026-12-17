# Implement round 1

This work was done by hand on `fix/windows-442`, with TCW-235, TCW-236 and
TCW-238 (CLAUDE.md: TCW's own code is being changed).

## What was done

1. **Tests first, in `tests/test_hooks_shell.py`.** Three new tests:
   - `test_with_no_sh_a_warning_is_printed_once`;
   - `test_with_sh_nothing_is_printed`;
   - `test_off_windows_nothing_is_printed`.

   The `fresh_lookup` fixture clears `_warn_no_sh`'s cache too. Before the
   change they failed with `AttributeError: … _warn_no_sh`.
2. **`tcw/work/hooks.py`**: `_warn_no_sh` (`lru_cache`) prints the spec's
   line to standard error, and `shell_args` calls it on Windows when no
   `sh` is found.
3. **`test_a_grandchild_started_through_sh_does_not_survive_the_timeout_on_windows`**
   in `tests/test_generate_hook.py`, as Design 4.
   - The command is `"<python>" -c "<write getpid; sleep 60>" & sleep 30`,
     with a 2-second timeout.
   - It is skipped without an `sh`.
4. **`tests/test_static_guards.py`** exempts `work/hooks.py:_warn_no_sh`
   from the rule against naming git. The warning names Git for Windows,
   since that is where the `sh` comes from. The full run found this.
5. **Documentation**:
   - `docs/guide/configuration.md` and `skills/configure/references/work.md`:
     "(cmd only where there is none, and TCW then prints a warning that says
     so)";
   - S-12: the hooks requirement, and the timeout requirement naming its
     test;
   - changelog: Added and Internal;
   - release note: Improvements.

**Mutation checks.** Each was reverted after it went red.

| Mutation | What went red, and why |
| --- | --- |
| No `lru_cache` on `_warn_no_sh` | `test_with_no_sh_a_warning_is_printed_once`: the warning was printed twice |
| `_kill_group`'s `taskkill /F /T` made a no-op (`taskkill /?`) | The new test: "grandchild 31104, started through sh, outlived the timeout". Its `finally` then killed the grandchild |

**By hand,** with this branch's `tcw`, in a scratch project with a plan
binding `generate: echo generated-by-hook`:

- With `PATH=/c/Windows/System32:/c/Windows`, `tcw work stage prompt plan`
  printed the warning once, then `generated-by-hook`, which cmd ran.
- With the usual `PATH`, it printed no warning (count: 0).

## Tests

Run just now, on Windows 11, at 068af96e:
`pytest -n 10 -q -p no:cacheprovider` gave **10006 passed, 196 skipped, 0
failed**.

## What the plan or spec got wrong

- **The static guard in step 4** was not in the plan. Every function whose
  message names git must be listed there, and the spec's own warning text
  names Git for Windows.
- Otherwise none. The spec's probe, that the kill through `sh` already
  works, held: the new test passed before any change. It is a guard, as the
  spec said.

## Records changed

None: `capabilities.yaml` is empty.

## Rejections answered

None: this is round 1.

## Autonomous decisions

- **No setting turns the warning off** (spec Design). It prints once per
  process, and only where no `sh` exists, so a cmd-hook user sees one line
  per command. Settled at spec time.
