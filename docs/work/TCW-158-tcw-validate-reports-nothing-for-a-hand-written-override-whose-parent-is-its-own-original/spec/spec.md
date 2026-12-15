# Spec — tcw validate reports nothing for a hand-written override whose parent is its own original

Written in an autonomous run with no requester present. Every decision taken
in the requester's place is marked **Decision**, with its reason and the
option not taken. Code references are to `main` at `9590f123` (2026-12-15).

## Capability changes

Changed (declared in `capabilities.yaml`; no record is written at this stage):

- `tcw.capabilities/capabilities/validate-capabilities`: an override whose
  `parent` names the capability it overrides, or any other member of its
  path's chain of inherited copies, is an error.
- `tcw.capabilities/taxonomy/validate-the-taxonomy`: the same for a term.
- `tcw.capabilities/taxonomy/override-an-inherited-term`: `tcw taxonomy add`
  at an inherited path refuses a `--parent` that names the term it would
  override (Design 3).

## Reproduction

Checked on `main` with `tcw` 4.3.0, using the suite's own helpers
(`child_of` and `write_cap` in `tests/test_capabilities_federation.py`): a
project `base` with the capability `auth/login`, and a project `child` that
inherits from it and keeps an override of `auth/login` whose state file was
written by hand with `parent: base.capabilities/auth/login`.

```
$ tcw validate            # in child
0 errors, 0 warnings, 0 unresolved
```

`FsCapabilitiesStore.open(child).get_view("auth/login").parent` is
`base.capabilities/auth/login`: the override is shown with its own original
as its parent.

The same test with `parent: child.capabilities/auth/login` gives
`error: docs/capabilities/auth/login: parent names the object itself`, so only
a parent naming *another member of the chain* is missed.

The taxonomy has the same gap, and a command writes it: in a child of a
project with the term `login`,
`echo hi | tcw taxonomy add Login2 --slug login --parent base.taxonomy/login --flat`
exits 0, writes `docs/taxonomy/login/tcw-taxonomy.yaml` holding
`parent: base.taxonomy/login`, prints
`child.taxonomy/login overrides base.taxonomy/login`, and `tcw validate`
then reports `0 errors`. (Without `--flat`, `add` nests the new term inside
`login` instead, as `login/login`, which is not an override.)

What should happen: `tcw validate` reports such an override as an error,
as `tcw capabilities set --parent` refuses to write one.

## Problem

1. **Validate compares the parent with the object's own identifier only.**
   `FsTreeStore._parent_findings` (`tcw/store/fs.py:1292`), shared by the
   taxonomy and the capabilities stores (called at `:2891` and `:3711`),
   reports `parent names the object itself` only when
   `parent == obj.full_id` (`:1317-1318`). An override's own identifier is
   `child.capabilities/auth/login`; its original's is
   `base.capabilities/auth/login`. They differ, so the rule does not fire, and
   the parent then resolves (`_stored_ref`, `:1320`) because the original
   exists.
2. **`set --parent` already applies the wider rule.**
   `_refuse_parent_loop` (`tcw/store/fs.py:3575-3583`) refuses a parent at
   the same id-path that is this project's own object or any member of
   `self.chain(target.id_path)` (`chain`, `:1963-1970`: every project that has
   an object at the path, nearest first). Commit `38fbb34c` added that, with
   tests (`tests/test_capabilities_federation.py:304-325`); validate was not
   changed with it.
3. **`tcw taxonomy add` can write the same override.** `add`
   (`tcw/store/fs.py:2578`) hands an inherited path to `_add_override`
   (`:2673`), which writes `parent` whenever it differs from the inherited
   term's parent (`:2688-2689`) and never asks whether it names the term
   being overridden. Once validate reports such a term, `add` would write a
   record that the very next `tcw validate` calls an error.

**The docstring named in the request is not stale.** The request says
`_refuse_parent_loop`'s docstring (`:3576-3580`) names a `_parent_findings`
that no longer exists. It does exist, at `tcw/store/fs.py:1292`, and is the
function this item changes. No change is needed to that docstring; after this
item it is more accurate than before, since both functions apply the same
rule.

## Goals

1. `tcw validate` reports an error at an override whose `parent` names any
   member of its id-path's chain, in both the capabilities and the taxonomy
   store.
2. The message is the one validate already gives for a parent naming the
   object itself, so one rule has one message.
3. `tcw taxonomy add` at an inherited path refuses such a parent before
   writing anything, as `tcw capabilities set --parent` does.

## Non-goals

- Changing what `tcw capabilities set --parent` refuses, or its message.
- Fixing such a file automatically.
- The refusal of a `parent` written as `tcw://base.capabilities/auth/login` or
  as a bare path: both are already errors (a TCW 3.x reference), seen while
  reproducing.
- A parent naming an object at the same id-path in a project this one does
  not inherit from. That is a different capability, so it is allowed today
  and stays allowed.
- Web editing: neither `update_term` nor `update_capability` sets `parent`
  (`tcw/store/fs.py:2973`, `:3893`), so the web app cannot write this.

## Design

1. **Validate.** In `_parent_findings`, the "names the object itself" test
   becomes: `parent == obj.full_id`, **or** `parent.id_path == id_path` and
   `parent` is a member of `self.chain(id_path)`. This is exactly the test
   `_refuse_parent_loop` makes (`:3582`), applied to the declared parent.
   `chain` builds the path's combined view and can fail when a source
   cannot be read (`InheritedUnavailable`, a broken state file). When it
   does, this test is skipped for that object: the view problem is reported
   by the checks that already report it (`check` reports a view that cannot
   be built as a could-not-check finding), and the parent's own resolution
   still runs.
   When the test fires, the parent is not also resolved, as today for the
   own-identifier case, so one finding is printed, not two.
2. **Message.** `parent names the object itself`, the message validate
   already prints for this rule (`:1318`) and the one
   `docs/guide/linking-and-validation.md:289` documents. **Decision**: keep
   validate's own wording rather than switch to `set`'s
   `parent names the capability itself`. The request asks for "the same
   words `set --parent` uses"; the two differ only in "object" against
   "capability", and validate's rule is shared by both stores, where "the
   capability" would be wrong for a term. The option not taken: a message per
   store (`... the capability itself`, `... the term itself`), which would
   change the existing finding's text for no reader's benefit.
3. **`tcw taxonomy add`.** In `add`, when the new term's path is inherited
   (`inherited is not None`, `:2626`) and `parent_term.full_id` is in
   `self.chain(full)`, raise `UsageError("parent names the term itself")`
   (exit 2) before anything is written. **Decision**: include this, though
   the request names only validate. Without it, this item would make a
   command write a record that validate then rejects, which is the very
   inconsistency the request describes, in the other direction. The option
   not taken: leave `add` alone and file a separate item.
   The capabilities store needs no such change: `tcw capabilities add` at an
   inherited path is refused already (`override-inherited` record), and
   `set --parent` refuses this parent.
4. **Docstrings.** `_parent_findings`'s docstring gains "or, in an override,
   the object it overrides (any member of its path's chain)". The guide row
   `docs/guide/linking-and-validation.md:289` reads
   `... that names the object itself, or, in an override, the object it
   overrides`.

## Abstraction litmus test

No new operation. Design 1 changes a validate rule inside the filesystem
stores' shared code and uses `chain`, an existing store question any store can
answer ("which projects have an object at this path"). Design 3 adds a refusal
to the existing `add` operation. A non-filesystem store would make the same
comparison from the same answers.

## Use cases

- **UC-2, UC-3, UC-4** (a project that inherits records from another, a
  library, a monorepo, a planning workspace): this is only reachable where a
  project inherits a capability or term, so these are the cases it fixes. In
  each, an override whose parent is its original is reported; one whose
  parent is an unrelated object, in its own project or another, is not.
  Several levels of inheritance (UC-3): the test is membership of the whole
  chain, so a parent naming the grandparent project's copy is reported too.
- **UC-6** (a related project not on this machine): when the chain cannot be
  built because a source is missing, Design 1 skips this test and the
  existing could-not-check finding stands; nothing becomes an error because a
  project is absent.
- **UC-1** (single project): costs nothing; with no sources, `chain` holds at
  most this project's own identifier, which the existing test already
  covered.
- **S-3** (backend): taxonomy and capabilities are files in both modes; no
  difference.

Checklist: 1 (looks for things) — reads only the active project's view, as
`check` already does. 2 (whose things) — writes nothing; `add`'s refusal
writes nothing. 3 (reads across projects) — `chain` reads the sources the
view already reads; missing ones as above. 4–6 — no backend, person or
harness assumption. 7 — `add` refuses before writing. 8 — none. 9 — no file
format change. 10 — tests use a two-level and a three-level family.

## Acceptance criteria

1. In a project `child` that inherits `auth/login` from `base`, an override
   whose state file has `parent: base.capabilities/auth/login` makes
   `tcw validate` (run in `child`) print
   `error: docs/capabilities/auth/login: parent names the object itself`
   and exit 1. No `dangling parent ref` or other parent finding is printed for
   it.
2. The same with a three-level family (`grand` → `base` → `child`, each
   inheriting capabilities) and `parent: grand.capabilities/auth/login` in
   `child`'s override: the same finding, exit 1.
3. The same as 1 for a term: `child`'s override of `login` with
   `parent: base.taxonomy/login` gives
   `error: docs/taxonomy/login: parent names the object itself`, exit 1.
4. An override whose parent is a different capability (for example
   `base.capabilities/auth/session`, which exists) passes: no finding about
   its parent, exit 0.
5. A capability at `auth/login` in a project `other` that `child` does not
   inherit from, named as the parent of `child`'s override of `auth/login`,
   is not reported as naming the object itself.
6. In `child`, `echo hi | tcw taxonomy add Login2 --slug login --parent
   base.taxonomy/login --flat` exits 2 with
   `parent names the term itself` on standard error, and writes nothing:
   no file in `child` is added or changed (`docs/taxonomy/login` does not
   exist afterwards), and `tcw validate` in `child` then exits 0.
7. `tcw taxonomy add Login2 --slug login` (no `--parent`) in `child` still
   writes the override, as today.
8. The existing tests of `set --parent`
   (`tests/test_capabilities_federation.py:293-345`) and of validate's parent
   rules (`tests/test_tree_parents.py:158-180`) pass unchanged.
9. `docs/guide/linking-and-validation.md`'s row for this finding names the
   override case.

## Risks

- **`chain` raising inside validate.** Design 1 wraps it so a broken source
  cannot crash `check`; criterion 8's suite and a test with a missing source
  (plan step 1) guard that.
- **Two findings for one mistake.** If the new test fired *and* the parent
  were resolved, a reader would see two lines. Design 1 keeps the existing
  "else" so only one is printed; criterion 1 checks it.
- **Existing projects start failing.** A project holding such an override
  today passes and will fail. That is the fix; the finding names the file to
  edit.

## Autonomous decisions

- Question: should this item also make `tcw taxonomy add --flat` refuse a
  parent naming the term it overrides (Design 3), though the request names
  only validate? / Advisor 1 (a separate Opus agent) said: yes, fold it in. /
  Advisor 2 (Codex) said: yes, fold it in. / Chosen: fold it in, with a test
  beside the validate tests that the command refuses and writes nothing. /
  Why: both agreed; otherwise this item would leave a command that writes
  the very record validate now rejects.

## QA plan (to post)

QA plan

**What changed.** `tcw validate` now reports an override whose parent is the
capability or term it overrides, and `tcw taxonomy add` refuses to write one.

**Environment.** A machine with this branch's `tcw` installed; two empty
folders beside each other, `base` and `child`, each a git repository made a
TCW project (`tcw project new --id base`, `tcw project new --id child`), with
`child`'s `.tcw/tcw-config.yaml` naming `base` under `parents:` and its
manifest placing `base` at `../base`. No accounts needed.

**Scenarios.**

1. In `base`, `tcw capabilities add auth/login --status Supported`. In
   `child`, `tcw capabilities set auth/login --status Missing` (writes an
   override), then edit `child/docs/capabilities/auth/login/tcw-capability.yaml`
   by hand to add `parent: base.capabilities/auth/login`. Run `tcw validate`
   in `child`. Expected: one line
   `error: docs/capabilities/auth/login: parent names the object itself`,
   exit code 1.
2. Change that line to `parent: base.capabilities/auth/session` after adding
   `auth/session` in `base`. Expected: no error about the parent, exit 0.
3. In `base`, `echo x | tcw taxonomy add Login`. In `child`,
   `echo hi | tcw taxonomy add Login2 --slug login --parent base.taxonomy/login --flat`.
   Expected: refused with `parent names the term itself`, exit 2, no
   `child/docs/taxonomy/login` folder, and `git status` in `child` shows no
   new or changed file. `tcw validate` in `child` then exits 0.
4. In `child`, `echo hi | tcw taxonomy add Login2 --slug login`. Expected:
   writes the override as before, exit 0.

**Not tested.** Web editing (it cannot set a parent); `tcw capabilities set
--parent`, which is unchanged.
