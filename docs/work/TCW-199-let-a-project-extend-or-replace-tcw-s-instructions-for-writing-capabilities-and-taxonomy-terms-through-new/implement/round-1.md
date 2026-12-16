# Implement round 1

Worked by hand, as `CLAUDE.md` says for a change to TCW's own code: the item
was moved in Jira directly and its folder committed by hand. Branch `impl-199`,
in its own worktree with its own virtual environment.

## What was built, by plan step

1. **Configuration.** `capabilities.procedures.create` and
   `taxonomy.procedures.create` are chain lists parsed by
   `tcw/axis_procedures.py` with the work procedures' binding parser. They are
   personal keys, carry a built-in `[{builtin: true}]`, are listed by
   `tcw/config_keys.py`, and are parsed on both paths of `load_config`,
   including the early return for an unreadable file. A `when:` binding and an
   unknown id are refused with their key path.
2. **Packaged text.** `tcw/capabilities/procedures/create.md` and
   `tcw/taxonomy/procedures/create.md`, shipped as package data and loaded by
   `load_builtins` with the same checks as the work procedures (missing, empty
   or stray file refused by name). `tcw project config` names each beside its
   built-in entry.
3. **Commands.** `tcw capabilities procedure <id>` and
   `tcw taxonomy procedure <id>`, with `--no-exec`. They compose through the
   same resolver as `tcw work procedure`, read the project `-C` names, and
   print TCW's text with backend passages removed outside a project. The
   display helpers they share with the work commands moved to
   `tcw/prompt_output.py`; the work commands' output is unchanged.
4. **`TCW_HOOK_AXIS`.** Every `generate:` script now gets it, and `axis` in
   the payload's `hook` object: `work` for stages and work procedures.
5. **Skills.** `skills/capabilities-create/SKILL.md` and
   `skills/taxonomy-create/SKILL.md`. The axis skills lost the wording
   guidance per Design 3.2 and 3.3, gained REQUIRED SUB-SKILL lines and the
   `-C` sentence. "Contradiction-detection" became "Checks on references", and
   the taxonomy skill's "Judgment" became "Writing terms with the commands".
   The implement prompt, the unattended-work procedure, the `work` skill, both
   setup references, `skills/README.md` and the Codex manifest point at the new
   skills or commands.
6. **Evals.** Cases B14 and B15. The customized fixture now sets a house rule
   in each new list, and the seeder checks that the rule reaches
   `tcw <axis> procedure create` before it returns. A fixture was seeded and
   both cases dry-run. **The paid run was not made.**
7. **Records.** The two taxonomy Features, the six new capabilities
   (`Supported`), and the five changed ones; `tcw validate`: 0 errors, 0
   warnings.

## Acceptance criteria

| AC | Evidence |
| -- | -------- |
| 1–14 | `tests/test_axis_procedures.py`, tests `test_c1_…` to `test_c14_…`, each run for both axes (45 tests). |
| 15–18 | `tests/test_create_skills.py`. |
| 19 | B14 and B15 in `evals/evals.json`; `test_eval_coverage`, `test_eval_grading` and `test_documentation_layout` pass. |
| 20 | The records above; `tcw validate` clean. |

## Deviations from the plan

- **The keys are documented in `skills/configure/references/work.md`, not
  `stores.md`** (criterion 18, plan steps and Documentation Sync table).
  `stores.md` is about where a store lives, and the new lists have the same
  shape as `work.procedures`, which `work.md` already documents; the two
  sections sit right after it. `personal.md` and the guide link there, and
  `tests/test_create_skills.py` checks `work.md`.
- **Records.** No existing Feature covers configuring an axis's writing
  rules, unlike `configurable-work-lifecycle` for work, so the four
  `configure-…` and `read-…` capabilities use the new `…-create-skill`
  Features, with `Subject` `capability` or `term`.
- **The implement prompt names the two commands, not the two skills**
  (criterion 16 asked every Design 5.3 file to name its new skill). The prompt
  was already at its 60-line limit (`tests/test_shipped_prompts.py`), and it
  must work without the plugin, so the instruction went into step 6 in place of
  its old wording, with no line added. Its recorded bytes in
  `tests/fixtures/prompt_fallback/unconfigured.json` were changed for that step
  only, and the test's docstring says so.
- **Tests the plan did not list** pinned what this change extends and were
  updated: `tests/test_cli_contract.py` (two command rows),
  `tests/test_ownership_sweep.py` (`axis_procedures.py:run` reads the current
  folder, as `tcw work procedure` does), `tests/config/test_personal_allowlist.py`
  (the two personal keys), and the payload tests in
  `tests/work/test_cli_config.py` and `tests/work/test_compose.py` (`axis`).
  `skills/configure/references/work.md` documents `axis` in the payload.
- **The two skills' shared paragraphs are worded differently**, because
  TCW-201's near-copy test refuses two skills repeating a paragraph.

## Documentation Sync

Every entry from `tcw work docs` was evaluated at the end, through the
`documentation-sync` skill. Fired and answered: `docs/guide/configuration.md`,
`ai-harness.md` and `taxonomy-and-capabilities.md`; both `upcoming/` files;
the skills; `skills/configure/references/work.md` and `personal.md`;
`docs/development/use-cases.md` (the UC-3 gap and S-9). Not fired: `README.md`
(lists no skills or keys), `CONTRIBUTING.md`,
`docs/development/documentation.md` (no new folder), `docs/guide/jira.md`, the
examples' READMEs.

## Test suite

Bare `pytest` from the worktree's own environment, as CI runs it, on commit
`bb0404b9`: **9439 passed, 115 skipped**, 0 failed, in 19 minutes.
