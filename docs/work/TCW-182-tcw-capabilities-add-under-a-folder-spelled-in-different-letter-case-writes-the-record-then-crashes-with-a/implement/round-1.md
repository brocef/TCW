# Implement round 1

## Outcome

`tcw capabilities add` and `tcw taxonomy add` (and the web app's two create
routes, which call the same methods) now walk the whole path they would write,
reading each folder's listing, and refuse with exit 3 (HTTP 409) before
writing anything when a folder of the path exists spelled in other letter
case, a file stands where a folder would go, or the last part differs only in
case from an entry already there. The reproduced traceback is gone.

## What was done, step by step

| Step | What | Commit |
| ---- | ---- | ------ |
| 1 | `spelled_part` added to `tcw/object_folders.py`, holding `_moved_to`'s three refusals word for word; `_moved_to` calls it. No import loop (`tcw.output` imports nothing from `tcw`, `tcw.errors` only `tcw.exit`). Whole suite run on this commit alone: 9285 passed, 115 skipped. | `ba048165` |
| 2 | `tests/test_add_letter_case.py`, one test per spec criterion 1-7 plus the `--parent` walk test, the failing ones marked `xfail(strict=True)` | `983e5830` |
| 3 | `_refuse_other_spelling(root, path)` in `tcw/store/fs.py`, called in both `add`s after the `_within_store` check and before "already exists"; xfail marks removed | this round's last commit |
| 4 | two tests in `tests/serve/test_records.py` for the 409 on both routes; no change to `tcw/serve/` | this round's last commit |
| 5 | documentation (below) | this round's last commit |

### Red before green

Before step 3, with the tests unmarked, on macOS:

- AC 1 and AC 4 failed on `AttributeError: 'NoneType' object has no attribute 'origin'` at `tcw/capabilities/cli.py:113`, the bug as reported.
- AC 2, 3 and 7 failed on the message naming the typed spelling (`capability already exists: AUTH`, `... Auth/Login`, `term already exists: refunds`).
- AC 5 failed with exit 1, `[Errno 20] Not a directory`.
- The two web tests, with `tcw/store/fs.py` stashed: the capability route answered **500** (`'NoneType' object has no attribute 'capability'`), and the term route 409 with `term already exists: refunds`.
- AC 6 passed from the start (it guards that the exact spelling is still accepted); a mutant that refused every exact middle part turned it red (`tcw capabilities add: mutant`, exit 3), so it observes what it claims.

### Test result

Whole suite, `.venv/bin/pytest` from the worktree root, run just now:
`9297 passed, 115 skipped in 1086.33s` (exit 0).

`tcw validate` in the worktree: `0 errors, 0 warnings, 0 unresolved`.
`tests/test_documentation_layout.py` and `tests/test_documented_cli_surface.py`: 748 passed.

### QA plan, by hand on macOS

In a new scratch project (`git init`, `tcw project new --id demo`), with this
worktree's `tcw`:

```
$ tcw capabilities add auth/login --status Supported
tcw capabilities add: 'auth' in auth/login is spelled Auth here (docs/capabilities/Auth); letter case counts in an id-path, so give it as Auth
exit 3
$ tcw capabilities add AUTH --status Supported
tcw capabilities add: 'AUTH' in AUTH differs only in letter case from Auth here (docs/capabilities/Auth), which already exists; letter case counts in an id-path, and a folder cannot be made beside one whose name differs from it only in letter case
exit 3
$ tcw capabilities add Auth/login --status Supported
...
demo.capabilities/Auth/login
exit 0
$ tcw capabilities add Login --parent Auth --status Supported
tcw capabilities add: 'Login' in Auth/Login differs only in letter case from login here (docs/capabilities/Auth/login), which already exists; ...
exit 3
$ tcw taxonomy add refunds          (after mkdir docs/taxonomy/Refunds)
tcw taxonomy add: 'refunds' in refunds differs only in letter case from Refunds here (docs/taxonomy/Refunds), which already exists; ...
exit 3
$ tcw capabilities add notes/x      (after touch docs/capabilities/notes)
tcw capabilities add: 'notes' in notes/x is a file here (docs/capabilities/notes); a folder cannot be made where a file is
exit 3
```

`find` afterwards showed only `Auth`, `Auth/login` and `Refunds`. QA step 5
(creating from the `tcw serve` page) was not run by hand; the route is covered
by the two web tests, the page's display of a 409 is not. Linux: not run
locally; the CI run on `ubuntu-latest` is the check on a disk that respects
case and must be read before review.

## What the plan or spec got wrong

- **Plan step 3's `--parent` test cannot be written as planned.**
  `tcw capabilities add sub/x --parent Auth` is refused earlier, with exit 2,
  by `_inside` (a path read inside a capability's folder must be one part
  deep), so it never reaches the walk. The test instead makes a hand-made
  folder `Auth/X` and runs `tcw capabilities add x --parent Auth`, which is
  refused with `'x' in Auth/x differs only in letter case from X here`: a walk
  of only the typed `x` from the store root would find nothing, so it still
  proves the walk covers the parent's folders.
- Plan step 2 put the new tests' expected failures down per criterion; they
  matched (see "Red before green"), except that the plan expected nothing of
  the web route before the fix: it answered 500, not 409, which the spec's
  Problem section did not record.

## Records changed

- `docs/capabilities/capabilities/add-a-capability/description.md`: a path one
  of whose folders exists in other letter case is refused (exit 3), naming the
  folder as spelled on disk, on both kinds of disk.
- `docs/capabilities/taxonomy/add-a-term/description.md`: the same for a term.

Both are the ones `capabilities.yaml` declares as changed. No taxonomy change.

## Documentation entries

- Release notes and changelog: new `upcoming/` files named by the item folder.
- `docs/guide/linking-and-validation.md` (Guide-Topic-Change): the id-path
  paragraph now says the two `add` commands refuse a folder in other letter
  case.
- README, CONTRIBUTING, documentation layout, Jira guide, examples, skills,
  configure references, use cases: do not fire, as the plan's step 5 says.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- Plan step 3's `--parent` test rewritten as above / options: drop it, change
  the code so `_inside` comes later, or test with a last-part case variant /
  chosen: the last-part variant / why: it tests the same claim (the walk sees
  the parent's folders) without changing `_inside`, which is out of scope.
- Committed step 1 on the strength of a whole-suite run that started before
  the new test file existed (9285 passed); a second, redundant run was stopped
  / why: the machine was heavily loaded and the run had already covered the
  step-1 code.

Copied from the spec:

- Whether to share the per-part check with `tcw/move.py`, whether to include
  `tcw taxonomy add`, and whether to refuse with exit 3 / advisor 1 (a
  separate Opus agent) said: agreed with all three, and added two checks: say
  that the walk runs after the `--parent` placement step, and confirm that
  `tcw/object_folders.py` can import `shown` and `Refused` without an import
  loop / advisor 2 (Codex) said: agreed with all three, and corrected the
  Risks paragraph about existing `Auth`/`auth` pairs / chosen: share the
  check, include taxonomy, exit 3; both corrections applied / why: one
  function keeps a move's and an add's words from drifting, taxonomy `add`
  has the same flaw, and exit 3 is what the existing "already exists" and
  move refusals use.
- Naming the shared function `spelled_part` and placing it in
  `tcw/object_folders.py` beside `exact_child` / not significant.
- Leaving `set` writing an override at an inherited path out of scope, as a
  follow-up candidate / not significant.
- Leaving `tcw work new` out of scope / not significant.
- Not cleaning up records already written under a mismatched folder / not
  significant.
- Leaving `_warn_folder` unchanged / not significant.
