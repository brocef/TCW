# Spec — A move to where an object already is says so

## Capability changes

Changed (declared in `capabilities.yaml`; no new or removed capability):

- `tcw.capabilities/taxonomy/rename-or-move-a-term`
- `tcw.capabilities/capabilities/rename-or-move-a-capability`
- `tcw.capabilities/work/move-a-work-item`

Each gains one sentence: a move to the place the object is already in is
refused, saying where it already is and that nothing was changed. No taxonomy
term changes.

## Reproduction

Run on 2026-12-01 with the checkout at `83b64925` (`tcw 4.1.2`, which imports
from this checkout), in a scratch project made with `tcw project new --id demo`
holding a term `widget` with `widget/part` inside it, capabilities `toplevel`
and `auth/login`, and one work item:

```
$ tcw taxonomy move widget --top
tcw taxonomy move: demo.taxonomy/widget already has that name
exit=3
$ tcw taxonomy move widget/part --into widget
tcw taxonomy move: demo.taxonomy/widget/part already has that name
exit=3
$ tcw capabilities move toplevel --top
tcw capabilities move: demo.capabilities/toplevel already has that name
exit=3
$ tcw capabilities move auth/login --into auth
tcw capabilities move: demo.capabilities/auth/login already has that name
exit=3
$ tcw work move 2026-12-01-thing --top
tcw work move: demo.work/2026-12-01-thing already has that name
exit=3
$ tcw taxonomy move widget --top --json
tcw taxonomy move: demo.taxonomy/widget already has that name
exit=3
```

The filed follow-up (TCW-118's `resources/followups.md`, line 47) names an
override. That reproduces too, in a project `app` whose parent `core` has a
term and a capability `shared`, each overridden in `app`:

```
$ tcw taxonomy move shared --top
tcw taxonomy move: app.taxonomy/shared already has that name
exit=3
$ tcw capabilities move shared --top
tcw capabilities move: app.capabilities/shared already has that name
exit=3
```

In every case nothing was written (`git status` in the scratch project showed
only the files made before the commands). The exit code, 3, is right; the words
are not. The user asked for no name: "already has that name" reads as if the
command were a rename, and does not say the object is already where it was
asked to go, nor that nothing changed.

A rename to the same name prints the same words, and there they are right:

```
$ tcw taxonomy rename widget widget
tcw taxonomy rename: demo.taxonomy/widget already has that name
exit=3
```

## Problem

All five commands (`tcw taxonomy move|rename`, `tcw capabilities move|rename`,
`tcw work move|rename`) run `move_object` in `tcw/move.py`. For a move, it
computes the new id-path with `_moved_to` (`tcw/move.py:361`):

- `--top` returns the object's last part (`tcw/move.py:160-161`), which equals
  the old id-path when the object is already at the top;
- `--into <P>` returns `<P>/<last part>` (`tcw/move.py:220`), which equals the
  old id-path when `<P>` is the folder the object is already in.

`move_object` then runs check c, `_check_free` (`tcw/move.py:363`), whose first
test refuses an unchanged id-path with `<full id> already has that name`
(`tcw/move.py:246-247`). Those words were written for a rename: TCW-114 Design
5.4 (c) took them from the Jira backend's rename ("A new identifier equal to the
old one is refused (exit 3, `<full id> already has that name`, today's Jira
message"). The move path reaches the same test without its own words.

Check c runs before check g, the override check (`tcw/move.py:367`), so an
override already at the top also gets the rename wording rather than a message
about where it is.

## Goals

1. `move --top` on an object already at the top of its store is refused with
   exit 3 and the message
   `<full id> is already at the top of the store; nothing was changed`.
2. `move --into <P>` where `<P>` is the folder the object is already in is
   refused with exit 3 and the message
   `<full id> is already in <P's id-path>; nothing was changed`.
3. Both hold for all three stores (taxonomy, capabilities, work), with or
   without `--json`, and for an override of an inherited term or capability.
4. Nothing is written in either case, as today.

## Non-goals

- What `move --into` and `--top` do to `parent:` (TCW-121).
- The rename message. `<full id> already has that name` stays for
  `rename` to the same name, where it is accurate.
- Changing the exit code. It stays 3 ("a legal request that a rule or a gate
  turned down; nothing changed", `tcw/exit.py:13`), matching the refused
  rename and TCW-114 Design 5.4 (c).
- Making a no-op move succeed with exit 0. See Decisions.
- No-op messages of other commands (`tcw work advance --to` its own stage,
  `tcw taxonomy set` with nothing to change). See the sweep under Design.

## Design

The move path gets its own words, decided where the destination is computed.
In `_moved_to` (`tcw/move.py:152-220`), after the destination is worked out and
checked (check b), and before it is returned:

- for `--top`: when the last part equals the old id-path, raise `Refused`
  (exit 3) with `<full id> is already at the top of the store; nothing was
  changed`;
- for `--into`: when `<joined>/<last>` equals the old id-path, raise `Refused`
  (exit 3) with `<full id> is already in <joined>; nothing was changed`, where
  `<joined>` is the destination as resolved to an id-path (so `--into
  demo.taxonomy/widget`, `--into widget` and `--into widget/` all name
  `widget`; for work, a ticket key given to `--into` names the folder of the
  item carrying it).

`_check_free`'s same-identifier test stays, for `rename`. A move never reaches
it with an unchanged id-path any more.

Because the new test sits in step b, it runs before check g, so an override
already at the top is told it is already there, not that an override is not
moved: the command asked for no move at all, and "already at the top" is the
true and more useful answer.

**Sweep.** Every rename and move of every store goes through `move_object`
(callers: `add_tree_commands` at `tcw/move.py:488-495`, installed by
`tcw/taxonomy/cli.py:241` and `tcw/capabilities/cli.py:349`, and
`tcw/work/cli.py:557-567` for work), and nothing else in `tcw/` imports it,
the web app included, so
this one change covers every place a move can be a no-op. The sweep was
narrowed to moves and renames: no-op handling of other commands is a
different message in a different command, and none was reported.

### Decisions made without the requester

This item was specified in an autonomous run with no one to ask. Each choice
below is the one taken, and the assumption behind it.

1. **`--into` the current folder is fixed too.** The request names only
   `--top`, but `--into` the folder the object is in is the same defect on the
   same line, and the spec stage asks for a repository-wide sweep. Assumed:
   the requester wants every no-op move to say so, not only the one noticed.
2. **The exit code stays 3, and the command is still a refusal.** A no-op move
   could instead succeed quietly (exit 0, nothing printed). Kept as a refusal
   because TCW-114 Design 5.4 (c) decided an unchanged identifier is refused,
   the request's proposed wording says "the exit code stays as today", and a
   script that moves something and then reads `->` lines would otherwise see
   success with no line. Assumed: nobody relies on a no-op move succeeding.
3. **The override case gets the "already at the top" message**, not the
   override refusal, as explained under Design. Assumed: the follow-up that
   named the override wanted the true answer, not the override rule.
4. **Exact wording.** `is already at the top of the store; nothing was
   changed` and `is already in <id-path>; nothing was changed`, following the
   request's "says the object is already at the top and that nothing was
   changed". "of the store" matches the commands' own help ("put its folder at
   the top of the store").
5. **Capability records are updated**, one sentence each, because the words a
   user sees changed. Assumed: a corrected refusal is worth recording in the
   ledger rather than declaring no capability change.

### Settled by the advisors at implement

The run consulted two read-only advisors in place of a person.

- **Exit code.** Both advisors chose to keep refusing with exit 3 and the
  messages above, confirming Decision 2. Nothing in this spec changed.
- **Where the check goes.** One advisor pointed out that the wrong words come
  from `_check_free`, which `rename` shares, and that a rename's "already has
  that name" must stay (pinned by `test_rename_to_the_same_name_is_refused`);
  the new check therefore belongs on the move path only, before
  `_check_free`, and not inside it. Checked against `tcw/move.py`: the
  Design above already puts it in `_moved_to`, which `move_object` calls only
  when no new name is given and before `_check_free`, so it meets that
  correction unchanged. Nothing in this spec changed.

## Abstraction litmus test

No new operation, and no operation changes. The test compares two id-paths
already computed by the model before any backend or store is called, so it
holds the same for the files backend, the Jira backend and the tree stores.

## Use cases

Dimensions touched: which backend keeps the work (S-3), and the messages a
person or an agent reads (S-2's "Messages must be complete sentences").

- **UC-1, UC-3, UC-4** (a project's own terms, capabilities and items): the
  message changes as described; nothing else does.
- **UC-2, UC-3, UC-7** (inherited terms and capabilities): an override already
  at the top or in its folder gets the "already" message; any real move of an
  override is still refused by check g, unchanged.
- **UC-5, S-3** (work kept in Jira): the test runs before the ticket check
  (check h) and before any Jira call, so a no-op move writes nothing to Jira,
  as today; the words are the same as for the files backend.
- **UC-6, S-8** (something not on this machine): unchanged. The test needs no
  ancestor, so an override at the top is told "already at the top" even when
  its ancestor is missing, where today it is told "already has that name";
  any real move still needs the ancestor and stops with exit 7.
- **S-2** (harness): the CLI prints the message, so Claude Code, Codex and Pi
  see the same words.
- **S-9** (versions): only a message changes; no file format.
- UC-8, S-1, S-4, S-5, S-6, S-7, S-10: not affected; nothing in the change
  reads configuration, people, copies of a checkout or other families.

Checklist: no store location, inheritance, configuration key or file format
changes; no new setup found, so `docs/use-cases.md` is not changed.

## Acceptance criteria

Each is checked by running the command in a project, and each also leaves
every file in the project byte-for-byte unchanged.

1. `tcw taxonomy move <term> --top` on a term at the top of the taxonomy store
   exits 3 and its standard error holds
   `<full id> is already at the top of the store; nothing was changed`, and
   does not hold `already has that name`.
2. `tcw taxonomy move <a>/<b> --into <a>` exits 3 with
   `<full id of a/b> is already in <a>; nothing was changed`; the same holds
   when `--into` is given as `<project>.taxonomy/<a>`.
3. Criteria 1 and 2 hold for `tcw capabilities move` and for `tcw work move`.
4. Criterion 1 holds with `--json` added.
5. For an override of an inherited capability whose path is at the top,
   `tcw capabilities move <path> --top` exits 3 with the criterion 1 message.
6. `tcw taxonomy rename <term> <its own last part>` still exits 3 with
   `already has that name` (and so does the existing
   `test_rename_to_the_same_name_is_refused` in `tests/work/test_move.py`).
7. Moves that do change the id-path behave as before: the existing tests in
   `tests/test_tree_move.py` and `tests/work/test_move.py` pass unchanged.

## Risks

- **A script matches the old words.** Anything that greps for
  `already has that name` after a move would stop matching. Low: the exit code
  is unchanged and is what scripts should test; nothing in this repository
  matches the words outside the rename test (searched `tcw/`, `tests/`,
  `skills/`, `docs/guide/`, `README.md`).
- **Order of checks.** Moving the test into step b means an override already in
  place no longer reaches check g. That is intended (Decision 3); a real move
  of an override is unaffected because its id-path changes.

## Notes

The follow-up's file reference (`tcw/move.py:224-225`, checked on `v4` at
`bb6adc7e`) has moved to `tcw/move.py:246-247` on `main` at `83b64925`.
