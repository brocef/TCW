# Implement round 1 — Report a ledger kept in an unfetched repository as unresolved in every tcw validate case

## What was done

1. **Tests first**, in `tests/test_validate.py`, `tests/test_store_provisioning.py`, `tests/work/test_gates.py` and `tests/test_parent_links.py`.
2. `InheritedUnavailable.absent`, and `_store_severity` in `tcw/validate.py` (D2, D3). The work store gets the check of an unusable `path` that the other two had.
3. After the review: `Locator` answers `unresolved` for a store not fetched (D5), `resolve_store` calls a fetched repository without its folder a wrong declaration (D6), and a `path` into a project that is not here no longer ends the run (D7).
4. The record `cli/validate-a-project`, the linking guide, the setup skill, the changelog and the release note.

## Checks

On the branch `fix/small-backlog`, which holds TCW-21, 160, 240 and 208:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `tcw validate`: 0 errors, 0 warnings. The QA plan by hand: every scenario passed; scenario 3 was run with a `path` that names a file.

## What the plan or the spec got wrong

- The spec looked at the stores and missed what names an object in them: one `Subject` still failed a fresh clone. D5 and criterion 7 were added.
- The spec took every `StoreNotProvisioned` for "not fetched". It was also raised for a fetched repository without the declared folder. D6 and criterion 8 were added.
- Any existing folder can be a store since 4.0, so "a `path` that holds no store" is one that names a file.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
- **Unresolved, and not an error**, for a project's own store that is not fetched. The request left this open. `StoreNotProvisioned` says of itself that nothing is wrong with the configuration, and an error would make every fresh clone fail (UC-6).
- **A checkout found as another project of the graph** that lacks the folder still counts as "not fetched": it may be at another commit.
