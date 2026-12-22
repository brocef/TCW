# Plan — Title guide sections with registered taxonomy terms, and nest them

Work happens on branch `tcw-276-guide-titles`, in a git worktree with its own
`.venv`. "The report" is the guide's file in `resources/audit/`; `combined.md`
there wins where the two differ. Commit after every step.

After each step, run together: the tests that read the guides, skills and
ledgers, `tcw validate`, and `pnpm prettify:check`. The full suite runs at the
end of each part.

**The gate.** Move the item to `implement`, and commit the start file that
writes, before step 3. Every rename command also rewrites this item's own
`capabilities.yaml`: after steps 3 and 6, put the old identifiers back under
`removed:`. Then run the gate with the worktree's `tcw`
(`tcw work advance TCW-276 --dry-run`) and read what it names. After step 7 the
item is moved by hand, so the gate is run this way before each hand move.

## Part A: the model guide

1. **Contents test.** Create `tests/test_guide_contents.py`: for each file in
   `docs/guide/`, the Contents list matches the headings after it in text,
   order, level and link, including `####`. Headings inside code blocks are
   ignored. Proof: it passes on today's guides, and fails when a line is
   removed, a heading renamed, or a level changed.
2. **The rule.** `docs/development/documentation.md`: add "How guide sections
   are titled", holding design rules 1, 2 and 4 of the spec. Proof: criterion 5,
   except for its links, which steps 4 and 7 to 14 finish.
3. **The first terms.** In `docs/taxonomy/`: add `object`, `ledger`,
   `inheritance`, `dynamic-prompting`, `procedure`, `binding`,
   `documentation-entry` and `ai-harness`; correct `work-item/lifecycle-hook`,
   `configurable-work-lifecycle` and `config-layer`. In `docs/capabilities/`:
   point `work/configure-procedures`, `work/run-a-procedure`,
   `work/run-a-lifecycle-stage`, `work/configure-the-work-lifecycle` and
   `work/declare-which-documents-track-which-changes` at them, and rename
   `work/read-the-documentation-gate-for-a-change`, its display name and the
   text of links to it included. Use the definitions in the
   reports, following `tcw taxonomy procedure create` and
   `tcw capabilities procedure create`. Proof: `tcw validate`.
4. **`docs/guide/configuration.md`**, by its report, with "Turning stages on
   and off" as the title for stages. In the same step:
    - correct the sentence on the output limit, and state no default values;
    - bring in inherited tags, and the refused `tags rm` sample, from the work
      guide, so this guide is complete when the user reads it;
    - before cutting a hook detail, find it in
      `skills/configure/references/work.md`, and add it there if it is missing;
    - update the links listed in part 6 of the report, in the guides,
      `docs/development/documentation.md`, `docs/upgrading/`, `skills/` and
      `examples/`;
    - `docs/guide/ai-harness.md`: "Giving skills your own instructions" names
      Dynamic Prompting and links to it and to Configurable Skills;
    - update `tests/test_git_example.py`, `tests/test_dynamic_skill_marker.py`,
      and `ALLOWED` in `tests/test_one_owner_per_fact.py`.
   Proof: the link test, those three files, and
   `tests/test_create_skills.py`.
5. **Review.** Run the full suite, have a read-only reviewer compare the old
   and new guide for lost facts, then ask the user to read the guide. Part B
   starts when the user accepts it; what they change is applied to
   `documentation.md` first, so that the other guides follow it.

## Part B: the other guides

6. **The rest of the terms and capabilities** in `capabilities.yaml`. Use
   `tcw taxonomy rename` and `move`, and `tcw capabilities rename`, for renames,
   so that references follow, then edit each display name, description
   and link text by hand. Update `tests/test_ledger_3_0.py:25` and `:48`, and
   the reason at `tests/doc_vocabulary.py:42`. Proof: `tcw validate`; every declared object
   exists, or is gone if it was removed.
7. **The gate's name.** `tcw/work/model.py`: the constant's value becomes
   `ledger`, and the names in `tcw/work/model.py`, `tcw/work/gates.py`,
   `tcw/work/advance.py` and `tcw/validate.py` follow, except
   `records_problems` and `RecordsReader`, which name what is read, not the gate. Change
   `tests/work/test_advance.py`, `tests/work/test_gates.py`,
   `tests/work/test_stage_table.py` and `tests/test_examples.py` first, and see
   them fail. Then `skills/capabilities/SKILL.md`,
   `skills/configure/references/work.md`, `examples/unary/README.md`,
   `.tcw/prompts/lifecycle/review.md`, `evals/seed_fixture.py`,
   `evals/evals.json`, and the guides. Proof: criterion 6.
8. **`docs/guide/multi-repo.md`**, with what comes in from the work, Jira and
   taxonomy guides, and `ALLOWED` in `tests/test_one_owner_per_fact.py` if the
   manifest paragraph changes.
9. **`docs/guide/cli.md`**, with "Git State", how overrides are marked, and the
   names of people. `tests/test_cli_guide.py:12` takes the new heading.
10. **`docs/guide/taxonomy-and-capabilities.md`**, with `ALLOWED` in
    `tests/test_one_owner_per_fact.py`.
11. **`docs/guide/work.md`.**
12. **`docs/guide/linking-and-validation.md`.** Check each message's group
    against the code that prints it.
13. **`docs/guide/jira.md`.**
14. **`docs/guide/web-viewer.md`**, with "Building the client" moved to
    `CONTRIBUTING.md`, and "local web app" in `tcw/cli.py`,
    `tcw/serve/server.py` and the two `create.md` procedures. Then
    **`docs/guide/depend-on-tcw.md`**, and **`docs/guide/ai-harness.md`** last,
    since TCW-270 changes it too.

Each of steps 8 to 14 also updates every link in part 6 of its report. A text
that moves is added to its new home before it is cut. Where a guide
finished earlier receives text, it is opened again for it. Links are found by
searching for the heading, since the line numbers in the reports go out of date.
Before steps 9, 11, 13 and 14, merge `main` in, for TCW-270. Proof for
each: the contents and link tests, and a search for `record` in that guide
(criterion 4).

15. **Sweep.** Search `docs/guide/`, `docs/taxonomy/` and `docs/capabilities/`
    for `record`, "viewer", "namespace folder" and "tracker key"; settle each,
    and list what stays. Check criterion 7 line by line against `combined.md`.

## Documentation Sync

16. `README.md`: links and titles that name a guide or section.
17. `CONTRIBUTING.md`: done in step 14. `docs/development/documentation.md`:
    done in steps 2 and 4 to 14.
18. `docs/development/use-cases.md`: S-13's title and text, and the "active
    project" wording.
19. `skills/`: links, and the gate's name. `skills/configure/references/`: only
    facts a guide gave up.
20. `examples/README.md` and `examples/unary/README.md`: headings named in
    words, and the gate's message.
21. `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`: one file
    each, named by this item's folder. The notes say that guide sections were
    renamed, so old links may not reach them, and that `records gate:` is now
    `ledger gate:`. As 4.5.0 is cut but not
    published, both are then folded into its files, and
    `docs/changelogs/v4.5.0.md` takes the gate's new name.

## Verification

- **Lost facts** cannot be tested. A reviewer who did not write the change
  compares each guide's old and new text and names any fact found nowhere.
- **Readable by anyone who knows the product:** the reviewer reads the new
  descriptions as someone who is not an engineer.
- **Links on GitHub:** compare each guide's links with the anchors GitHub makes
  from the pushed branch, as was done when the contents lists were added.
- **Windows:** nothing here depends on the operating system except the tests,
  which CI runs there.

## Criteria and steps

| Criterion | Steps |
| --- | --- |
| 1 Headings | 4, 8 to 14 |
| 2 Contents test | 1 |
| 3 Ledgers | 3, 6 |
| 4 "Record" | 3, 4, 6, 8 to 15 |
| 5 The rule | 2, 4, 8 to 14 |
| 6 Gate's name | 7 |
| 7 Wrong statements | 3, 4, 6, 15 |
| 8 No lost fact | 4, 5, 8 to 14, Verification |
| 9 Full suite | 5, and after step 21 |
