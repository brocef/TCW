---
verdict: rejected
judges: 2
---

# Review round 2

**Who reviewed.** A separate read-only reviewer agent (the `tcw:reviewer`
agent), which wrote none of the code, judging implement round 2 at
`cd67c182`. It loaded the generic `tcw work stage prompt review` (102 lines,
read whole; this machine has no Jira credentials) and
`.tcw/prompts/lifecycle/review.md`. The session that wrote round 2 wrote this
record from its report.

## Checks

- **Bare `pytest -n 8`**, Windows 11: `669 failed, 9203 passed, 167 skipped`,
  the round's figure. Compared test by test with `main` (`edba3ef0`), no test
  fails here that passes there, apart from 79 in
  `tests/test_convert_records.py` and `tests/test_project_provision.py`,
  which `main` cannot load on Windows. 90 of `main`'s failures pass here.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`. Prettier passes on
  the ten changed Markdown files.
- Mutations in a scratch copy:
  - removing `_write_utf8()` turns all four output-encoding tests red;
  - removing `_drop_unread_body()` turns the new serve test red with
    `WinError 10053`;
  - both of review round 1's mutations now turn red.

## Each fix

1. **`_write_utf8`: right in intent, but one regression.**
   `reconfigure(encoding="utf-8")` resets the error handler to `strict`:
   stderr loses `backslashreplace` and stdout `surrogateescape`. A folder
   named with a lone surrogate (`docs/work/bad\udc80name`) turned
   `tcw validate`'s warning (exit 0) into
   `'utf-8' codec can't encode character '\udc80'` (exit 1). It also
   applies on any platform whose stream is not UTF-8, not only Windows.
2. **`_kill_group` without `killpg`: correct.** A real two-second hook
   (shell, Python, grandchild Python) ends in 3.2 s with the grandchild
   gone. With `/T` removed, the grandchild survives and the run takes
   13.2 s, but no test notices. An exited pid is harmless, because `Popen`
   holds its handle. `/T` cannot reach the children of a shell that has
   already exited; nothing hangs, but an orphan survives.
3. **`_drop_unread_body`: correct, with no new exposure.** A short body
   blocks its own handler thread exactly as a valid write's or the 413's
   already does. The server listens only on loopback, uses daemon threads
   and speaks HTTP/1.0. It still sets no socket timeout, which predates this
   change.
4. **UTF-8 in `evals/`: correct, but the claim is overstated.** Three
   `write_text` calls in `evals/seed_fixture.py` (lines 701, 712, 728) name
   no encoding; the text they write is ASCII today.
5. **112 subprocess decodings: correct and mechanical.** No test meant to
   decode anything else. Children that call `main()` rather than `run()`
   (`tests/work/test_cli_installed.py:34`,
   `tests/test_stdin_windows.py:408`) still write cp1252 on Windows; no test
   fails because of it today.
6. **Guards and skips: correct.**
7. **Round 1's findings: resolved.**

## Acceptance criteria

1–7 and 10 are met. 8 was met on the Mac in round 1. **9 is not met as
written:** `evals/run_evals.py` now differs from `b701928d`, through
TCW-223's merge and this branch's UTF-8 edits, and round 2 does not say so.
What criterion 9 protects is unchanged: the runner computes no refusals and
`timing.json` holds what it held.

## Findings

1. **Medium.** `_write_utf8` drops each stream's error handler: pass
   `errors=stream.errors`, with a test.
2. **Medium (records).** Record criterion 9's deviation and its reason.
3. **Medium (documentation).** `docs/development/use-cases.md` S-12 lists
   non-ASCII output printing wrongly as a known gap, which this change
   fixes for piped and redirected output. The Project-Setup-Change entry
   fires; round 2 said no other entry fires.
4. **Low.** Wording:
   - the changelog says the change applies "on Windows" and that
     `PYTHONIOENCODING` behaves as before, but a non-UTF-8
     `PYTHONIOENCODING` is now overridden, on any platform;
   - round 2 says a title with `é` crashed `tcw`, but `é` and `—` exist in
     cp1252; `→` does not.
5. **Low.** No test pins the whole-tree kill.
6. **Low.** The three un-encoded writes (fix 4).
7. **Info.**
   - 11 text-mode subprocess calls in `tcw/` decode in the locale, among
     them `tcw/work/hooks.py:78`, which passes a hook's output to stderr.
   - `taskkill` is found by name, not by full path.
   - `os.O_DIRECTORY` (`tcw/store/fs.py:4608`) breaks fetch and provision
     on Windows; that is TCW-207's subject.
   - `main` has 12 serve failures, not 13.
