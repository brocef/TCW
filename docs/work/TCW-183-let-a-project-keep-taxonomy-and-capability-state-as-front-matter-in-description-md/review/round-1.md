---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`), which did not write
the code, over `2e07eb5b..48ac24af`. Each finding below was checked against
the repository by the dispatching session before this round was written.

## Checks run

- **Suite as CI runs it**: bare `pytest` from the repository root at
  `1d24b861`, working tree clean: `8711 passed, 115 skipped in 1326.56s
  (0:22:06)`, exit 0. The two `tests/test_ownership_sweep.py` failures the
  implement round names are fixed.
- **Documentation entries**: the reviewer cannot invoke skills, so it read
  every entry `tcw work docs` prints against the difference by hand; every
  entry that fires has its change, and `docs/guide/jira.md` correctly does
  not. The `documentation-sync` skill itself was run by the author at the end
  of implement (implement round 1, "Documentation entries"); it is run again
  after the fixes below.

## Acceptance criteria

AC 1–20 are met as written, each with tests the reviewer read and most also
exercised by hand (AC 14 through the version-patched test only, since the
checkout is still 4.2.0; AC 1's "no test changed" holds except four tests
that list every command or key, which gained the new ones without any
assertion weakened). AC 8 is met as worded, but finding F1 is a case its
wording misses and the spec's Goals forbid.

## Findings

- **F1 (blocks acceptance).** `tcw/object_folders.py` `removal_blockers`
  counts a `description.md` below the folder only when its front matter is a
  mapping holding `tcw-version`. Under `front-matter`, every `description.md`
  outside `resources/` makes its folder a record, so a child whose front
  matter is broken, lacks `tcw-version`, or is missing is listed (with a
  problem) but deleted without a guard by `rm` of its parent: `taxonomy rm
  parent` exits 0 and removes `parent/child/description.md`. The same child
  under `state-file` is refused with exit 3. This breaks the Goal "no child is
  ever deleted unguarded, whichever layout", and makes
  `capabilities/remove-a-capability`, `taxonomy/remove-a-local-term` and
  `cli/keep-a-records-fields-as-front-matter` describe behaviour the code
  lacks. Spec 3.4 words the rule too narrowly; the spec shares the defect.
- **F2 (fold in).** `tcw/convert_records.py`: converting to `state-file`
  walks under front-matter rules, so an organising folder's `description.md`
  whose front matter lacks `tcw-version` is refused with a version message,
  in a project with nothing to convert. Towards `front-matter` the message
  should be Design 5.3's "this folder is not a record".
- **F3 (fold in).** YAML errors in front matter carry the file's line numbers
  in `tcw validate`, but other readers (`list`, `show`, `rm`) report the
  YAML's own line, one less. Spec 3.3 asks for the file's lines.
- **F4 (fold in).** `tcw/store/fs.py` `_View.unreadable_problem` matches a
  problem keyed by a child folder when asked for its parent, so `show parent`
  can report the child's problem. Found by reading; exit code is still 1.
- **F5 (narrowed).** Towards `front-matter`, a front-matter record whose YAML
  does not parse is not read, so not refused. It is already in the target
  layout and every command reports it, so no record is lost; the spec's "every
  record is read" is narrowed here to "every record the conversion changes".

## Records

Every path in `capabilities.yaml` exists. All describe the code except the
three named under F1, which state the removal guard as "a `description.md`
with front matter" while the code needs `tcw-version` too.

## What implement must do

1. F1: guard every `description.md` that makes a folder a record under
   `front-matter`, with a CLI-level `rm` test for a child with broken and with
   missing front matter; correct the three records.
2. F2, F3, F4.
