# Implement round 1

TCW-197 makes no change of its own. Its plan ("How the work is split") splits the scope the user chose on 2026-12-10, the smaller alternative, into two child items, and says TCW-197 is finished when both are. Both are completed and merged to `main`:

- **TCW-200**, "Fix the five places where the skills and the README disagree with TCW or are broken": the plan's child 1, D1 to D5. Its review round 1 was accepted after a multi review, and the lead session ran its qa.
- **TCW-201**, "Write down who owns each kind of documentation fact, and add tests that refuse new copies": the plan's child 2, the rules and the three guards, plus the split-table test the user added on 2026-12-11. Its review round 1 was accepted after a multi review, with its owed fix made, and the lead session ran its qa.

This round records where each acceptance criterion of TCW-197's spec was met. No code, test or document is changed under TCW-197 itself.

## Acceptance criteria, traced to the children

| AC | Where it was met |
| -- | ---------------- |
| AC-1 | Dropped by the user's choice of scope (spec, "Scope"). |
| AC-2 | TCW-200: D1 the inbox query (`skills/configure/references/jira.md`); D2 the provisioning copies cut to one sentence plus a link to `docs/guide/multi-repo.md#where-a-clone-may-be-placed`, four copies including `skills/setup/references/project.md`, as the user decided; D3 the README's Node.js line; D4 the hook-variable table; D5 date-or-ticket-key. TCW-196 repaired D4's "Binding kinds" table before TCW-200 ran. |
| AC-3 | No file was added to or removed from `skills/configure/references/` or `docs/guide/` by either child. No heading of the configuration reference changed. `tests/test_configuration_text_home.py` is unchanged. The only deletion under those folders since 2026-12-10 is `docs/guide/examples/commit-item-after-move.sh`, a script, which TCW-195 moved to `.tcw/hooks/`. |
| AC-4 | Dropped by the user's choice of scope. |
| AC-5 | TCW-201: Guard 1. The heading check now applies to every link into a Markdown file, and the scans cover 47 files. |
| AC-6 | TCW-201: Guard 2. `tests/test_one_owner_per_fact.py` has an allowed list of today's copies, and it fails when an allowed entry goes stale. |
| AC-7 | TCW-201: Guard 3. The four named entries in `.tcw/tcw-config.yaml` are reworded, plus `Documentation-Layout-Change`, and pinned in `tests/test_repo_lifecycle.py`. |
| AC-8 | Both children ran bare `pytest` as CI does: TCW-200 9096 passed; TCW-201, rebased onto everything else, 9285 passed, 115 skipped. `tests/test_exit_code_tables.py` is unchanged. |
| AC-9 | Waived by the user for TCW-200 ("Skip the evals", 2026-12-11). TCW-201 changes no skill text. |
| AC-10 | Neither child adds sample `tcw` output. Each child's review read its diff for new output blocks. TCW-192 added real samples separately, under its own spec. |
| AC-11 | TCW-200's implement round keeps the list of removed sentences, and its review checked the list row by row. |
| AC-12 | TCW-201: the "Who owns each kind of fact" section of `docs/development/documentation.md`. Its review checked it against Design 1 and 1a: all 8 rules, and all 17 rows with the same owners. |

## Follow-ups left by the children

- **TCW-203:** stricter documentation checks. Item 3 was done by TCW-201, and the note on TCW-203 says so.
- **TCW-202:** the message order in `rename` and `move`, found by TCW-192.
- **Not swept:** the overlaps O1 to O25, other than O7, are out of scope by the user's choice. Under the new rules they are brought into line when their sections are next edited ("Copies that already exist" in the rules document).
