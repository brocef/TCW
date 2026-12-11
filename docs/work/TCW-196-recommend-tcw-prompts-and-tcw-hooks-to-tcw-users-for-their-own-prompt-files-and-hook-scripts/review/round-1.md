---
verdict: rejected
judges: 1
---

# Review round 1

A multi review: a separate, read-only adversarial reviewer agent (which did
not write the code), plus Codex (read-only sandbox, confirmed in its header)
and the local model `bllm` (six slices, each checked before it ran). The lead
session wrote this file from the reviewer's report. Reviewed: branch
`impl-196` at `922a7944`, range `main...impl-196`.

## What must change (both belong to this change)

1. **The hook test cannot fail for the reason it names.**
   `test_a_move_runs_only_the_projects_own_hook` in
   `tests/test_tcw_folder_layout.py` passes even when stage bindings cross a
   parent link, for two reasons: the child's `post` list has no
   `inherit: true`, so an inherited parent list would be replaced, not added
   to; and both projects bind the same command, `sh .tcw/hooks/x.sh`, which
   hooks run from the running project's root (`tcw/work/hooks.py:79`), so an
   inherited parent command would run the child's own script. Confirmed by a
   mutation run: with `_inherited_part` in `tcw/config.py` passing `stages`,
   the prompt test fails as it should but the hook test passes. Fix: start
   each `post` list with `inherit: true` and give each project's script its
   own name; correct the implement round's claim that the test was checked.
2. **`docs/guide/configuration.md`, "Why there", says "`tcw validate` checks
   only the stores".** False: `validate()` starts with
   `config_findings(project_root)` (`tcw/validate.py:664`), which checks the
   configuration, including the `file:` "resolves outside" check this item's
   own test relies on. Fix: say it checks the configuration and the stores,
   not other files in `.tcw/`.

Optional, also in this change: the guide's binding example
`generate: .tcw/hooks/spec-notes.sh` runs the script directly, so it needs
its execute bit; `generate: sh .tcw/hooks/spec-notes.sh` matches the new
section's own example.

## Acceptance criteria

1. Met. 2. Met in substance; the fourth fact is worded inaccurately (finding
2). 3. Met (the grep exits 1, every named file exists). 4. Met. 5. Met
(`personal.md` points to the guide without naming git, which
`tests/test_shipped_text.py` forbids; documented in the round). 6. Met.
7. Met (`tcw validate` clean in a copy). 8. Met. 9. **Partly met**: the
hook check cannot fail (finding 1). 10. Met. 11. Met. 12. Met. 13. Met for
"no change under `tcw/`"; the full suite was taken from the implement round
(9102 passed, 115 skipped at `a2232b5d`), and the affected test files were
run in a copy (335 passed, 4 skipped; 168 passed). 14. Met.

`capabilities.yaml` lists two changed records; both describe what the code
does (a recommendation only; TCW creates and reads nothing under the two
folders).

## Reviewers' output

- Codex: usable (a bounded five-question prompt through `codex exec
  --sandbox read-only`, because `codex exec review` refuses `--base` with a
  custom prompt). It raised findings 1 and 2, both accepted; a point about
  tests run from the project root was narrowed to a note (it belongs to
  `Origin.folder`, which this item does not touch); a point about TCW-191's
  plan naming old paths was rejected (another item's record).
- `bllm`: usable for all six slices. It corroborated findings 1 and 2; two
  claims about `plan-context.sh` (non-POSIX quoting, glob order) were
  rejected after running the script under `/bin/sh` and `/bin/dash`.
- Combined with `impl-200`: a three-way merge of `README.md`,
  `skills/configure/SKILL.md` and `skills/configure/references/work.md`
  produced no conflicts; the changes do not overlap.

## Needs a separate change

None required. Possible later: a test that a `file:` binding and a hook
resolve from the project root when `tcw` runs from a subfolder.
