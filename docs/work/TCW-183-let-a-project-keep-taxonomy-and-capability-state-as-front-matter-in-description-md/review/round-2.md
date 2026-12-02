---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed by a second, fresh read-only agent (`tcw:reviewer`), which did not
write the code, over the whole item (`2e07eb5b..6cda22ee`) and this round's
fixes alone (`c5300295..6cda22ee`). Its findings were checked against the
repository by the dispatching session before this round was written.

## Checks run

- **Suite as CI runs it, by the reviewer**: bare `pytest` at `519be613`, tree
  clean: `8726 passed, 115 skipped in 1393.12s (0:23:13)`, exit 0.
- **Suite as CI runs it, after the fold-ins below**: bare `pytest` from the
  repository root, with every change named here in the tree: `8728 passed,
  115 skipped in 1556.60s (0:25:56)`, exit 0.
- **`tcw validate`** on this repository: 0 errors, 0 warnings.
- **Documentation entries**: the reviewer cannot invoke skills, so it read
  this round's documentation changes against the code; they match, except the
  changelog sentence in N2 below, now corrected. The `documentation-sync`
  skill was run by the author over implement round 2 (that round,
  "Documentation entries"), and over the fold-ins below: only
  `docs/changelogs/upcoming/` [Any-Code-Change] fires (N2); no CLI surface,
  key, skill-facing behaviour or use case changed.

## Round 1's findings

Each reproduced by hand by the reviewer in scratch projects:

- **F1 fixed.** Under `front-matter`, `taxonomy rm` and `capabilities rm` of a
  parent whose child's `description.md` has front matter without
  `tcw-version`, none, or front matter that does not parse: all exit 3,
  nothing deleted. `capabilities reset` of an override, and `taxonomy rm` of
  one, are guarded the same. The same setups under `state-file` behave as
  before, and a `description.md` in `resources/` does not block.
- **F2 fixed.** Converting a state-file project with an organising folder's
  front-matter `description.md` to `state-file` says there is nothing to
  convert; towards `front-matter` the refusal is "this folder is not a
  record".
- **F3 fixed.** `list`, `show`, `rm`, `rename`, `move` and `tcw validate` give
  a front-matter YAML error at the file's line and name the file; nothing is
  shifted twice, and state-file errors are not shifted.
- **F4 fixed.** A parent reports its own problem, not its child's.
- **F5**: the narrowing is reasonable; no record is lost.

## Acceptance criteria

AC 1–20 are met. AC 8 now also covers the case round 1 found
(`tests/test_record_layout_move.py`
`test_rm_refuses_while_a_child_record_with_broken_front_matter_is_below`,
six cases, and `test_rm_is_not_blocked_by_a_description_in_resources`). The
others are as round 1 recorded them, with this round's code touching none of
their behaviour and the suite green.

## Folded in at this review

Small findings of this round, fixed here rather than as a separate item:

- **N1.** `tcw project convert-records` read YAML with a bare `safe_load`, so
  a refusal named `<unicode string>` and the YAML's own line. Its reader now
  names the file and, for a `description.md`, counts lines from the opening
  `---`. While testing it, a second fault showed: in a project already kept as
  `front-matter`, a record whose YAML is broken was refused as "this folder is
  not a record". That check is only for a project about to convert, and now
  runs only then. Tests in `tests/test_convert_records.py`, each seen failing
  before its fix.
- **N2.** The changelog claimed the line fix went through `read_record` for
  every reader; it now names each reader's path.
- The two removal records now also say that under `state-file` a child
  `description.md` holding a record's front matter blocks removal, which the
  reviewer noted as an omission.

## Records

Every path in `capabilities.yaml` is present and describes what the code
does; the reviewer found no record naming behaviour the code lacks.

## Verdict

Accepted.
