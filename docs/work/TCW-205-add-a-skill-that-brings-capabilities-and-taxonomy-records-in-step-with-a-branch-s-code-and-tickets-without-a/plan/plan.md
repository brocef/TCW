# Plan — Add a skill that brings capabilities and taxonomy records in step with a branch's code and tickets, without a work item

1. `skills/extras-sync-records/SKILL.md` and `agents/openai.yaml` (Design 1 to 6).
2. One sentence each in the `capabilities` and `taxonomy` skills.
3. The lists and counts (Design 7): `skills/README.md`, `.codex-plugin/plugin.json`, `evals/coverage.py`, and the three tests. A test that the skill is kept for a person in both files.
4. The capability and the Feature, with the `capabilities-create` and `taxonomy-create` skills, and the item's `capabilities.yaml`.
5. `docs/guide/ai-harness.md`, `docs/guide/taxonomy-and-capabilities.md`, `docs/development/use-cases.md`, the changelog entry and the release note.
6. Criterion 4, in a scratch copy of the seeded project. The change: `render_report` gets a line with the dates covered (new), `compute_invoice` leaves out items without an amount (alters a recorded capability), and a ticket text says that items without an amount are refused with an error (contradicts the code). Once with `check`, once without, stopping at the proposal, then one approval.
