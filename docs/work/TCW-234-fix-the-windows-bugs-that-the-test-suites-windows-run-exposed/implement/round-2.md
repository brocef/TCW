# Implement round 2

This round answers review round 1, which was rejected. It was done by hand
on `fix/windows-sweep`, on top of 3124a8b6.

## Findings

1. **`check_versions.sh` allowed only 2 to 3 seconds.** The deadline is
   now `SECONDS + 4`: at least 3 whole seconds, at most 4.
   - New test `test_a_slow_cli_still_answers_in_time`: a `tcw` that
     answers after 2.6 s still gets its warning. It goes red with
     `SECONDS + 2`.
   - The hang test's bound moved from 4 s to 5 s, since the deadline can
     now take up to 4.
2. **The advice contradicted its command on Windows.**
   - `WRITTEN` names the shell its command is quoted for: "in a POSIX
     shell", or on Windows "in Command Prompt (in PowerShell, with '& '
     before it)". The "copy the text out by hand" clause is gone.
   - `_write_back`'s docstring and the test helper `written_back`'s
     docstring are updated.
   - TCW-159's test `test_the_windows_note_says_to_copy_the_text_by_hand`
     is now `test_the_advice_names_the_shell_its_command_is_quoted_for`,
     and checks each system's wording.
3. **cmd's operators outside its quotes.** New `for_command_prompt`
   (`tcw/migrate/execute.py`): `list2cmdline`, then a `^` before each `&`,
   `|`, `<`, `>` or `^` that cmd sees outside its quotes. To cmd, every
   `"` opens or closes a quote, `\"` included.
   - Its pure test,
     `test_command_prompt_sees_its_operators_escaped_outside_its_quotes`,
     runs on every system.
   - The end-to-end write-back test now also runs with
     `docs/a & b/c^d.md`, through cmd on Windows. (`|`, `<` and `>`
     cannot be in a Windows file name.)
   - Mutation check: without the escaping, both cases go red.
   - The gap left is recorded in S-12: in PowerShell such a `^` stays in
     the text, and cmd expands a `%name%`.
4. **Goal 3 had no test that goes red.** New
   `test_a_link_that_cannot_be_followed_does_not_stop_the_listing`
   (`tests/test_store_bounds.py`) makes a link with `os.symlink` and a
   target string written with `/`, and a second link that leads to
   itself.
   - With `tcw/object_folders.py` as before this item, both go red on
     Windows, with `[WinError 123]` and `[WinError 1921]`.
   - It is skipped where links cannot be made.
5. **The `_rm` gap is in S-12**: a read-only file on Windows makes a
   removal partial, named in the error.

## Low findings folded in

- Store-location docs say "absolute on any system (`/x`, `\x`, `C:/x`)":
  - `docs/guide/linking-and-validation.md`, both places;
  - `skills/configure/references/stores.md`;
  - the three configure-the-store-location records, which this item's
    `capabilities.yaml` now lists as changed.
- The drive check is an ASCII letter and a colon (`_DRIVE` in
  `tcw/config.py`). `1:x` and `é:x` are kept as relative names, and
  `test_a_relative_location_or_an_address_is_kept` has both. Mutation
  check: `PureWindowsPath(...).drive` turns them red.
- `walk`'s comment names the loop case.
- The changelog and release-note entries are updated.

## Tests

- Full suite (`.venv-pip`, `pytest -n 10`): `9937 passed, 196 skipped`, 0
  failed.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Autonomous decisions

- **Escape for cmd, and record the PowerShell gap.** The review offered
  either escaping or a known gap. Escaping makes the advice work in cmd
  for every path Windows can hold. A path with `&` or `^` is rare, and in
  PowerShell it still needs cmd. No advisor was consulted: the review
  named both options, and the code settles which one serves more users.
- **The `_rm` gap is recorded, not fixed.** The spec made it a non-goal,
  and nothing in TCW fails from it.
