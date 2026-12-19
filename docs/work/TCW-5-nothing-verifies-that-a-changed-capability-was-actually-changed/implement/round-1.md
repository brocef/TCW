# Implement round 1 — Nothing verifies that a changed: capability was actually changed

## What was done

1. **Tests first**, in `tests/work/test_advance.py`, `test_gates.py`, `test_declared_changes.py` and `tests/work/jira/test_jira_validate_offline.py`.
2. `own_revision` in `tcw/store/base.py` and `tcw/store/fs.py`: a token for what a record itself says, its fields, description and attachments.
3. `capabilities-start.yaml`, one of an item's own files (`tcw/work/layout.py`, `tcw/object_folders.py`). `tcw/work/gates.py` writes and reads it, and the records gate compares.
4. `tcw/work/advance.py` records the starts on the first move into implementation, before the `post` hooks, and names what could not be compared on the move out.
5. `tcw validate` reports a malformed file in both backends. A rename does not list the file as a mention.
6. The three records in `capabilities.yaml`, the guides for work, linking, Jira and the ledgers, the `capabilities` and `work` skills, the implement and review prompts, the changelog and the release note.

## Checks

- Bare `pytest`: `10243 passed, 199 skipped`, none failed, at `e976ecbfc`, which holds all twelve items of this batch and the correction to TCW-208. The files were split over eight `pytest` commands run at the same time.
- `tcw validate`: 0 errors, 0 warnings. The QA plan by hand: all five scenarios passed.

## What the plan or the spec got wrong

- The spec let an item go back to plan with nothing that says the work had begun. A record edited by then became the start, and the item was refused for a change it had made. The move back, and a discard, now write an empty file (D1, criterion 8).
- D3 hashed the files' text. TCW rewrites that text itself, so a conversion of the layout counted as a change. It now takes what the record says.
- The plan missed a record that describes the check for another project's ledger. The review found it.
- Reading the record to compare it can fail, and the first version of that then failed after the item had moved. It no longer does.
- Nothing said what a finished item does when it is reopened. It had no recorded start, so the same wrong refusal came back by that road. Reopening now leaves the empty file too.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
- **Compare with a recorded start.** Codex and a read-only second agent both recommended it, over an acknowledgement in the file, a warning, or reading the history of the repository.
- **Record once, also when there is nothing to record, and leave TCW's version line out:** taken from the second agent.
- **Rejected: rewriting the starts when a record is renamed.** An item whose change is the rename would be refused.
- **Not included: refusing an item with no `capabilities.yaml`.** The advisers split. The stage texts already ask for the file, and a refusal would stop projects that keep no ledger.
- **The code was written before the item's stages were moved**, and the spec and plan were completed around it.
