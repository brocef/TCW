---
verdict: accepted
judges: 1
---

# Review round 1 — Report a ledger kept in an unfetched repository as unresolved in every tcw validate case

**Who reviewed.** A separate read-only agent that did not write the code read the change at `6b612b959` against the spec, ran the affected tests and commands in its own clone, and broke the code in several places. It recommended rejecting this item for the first three faults under Findings, which are mended in `41b5c3f2c`. The session that wrote the code wrote this round and ran the long suites. After the fixes a second one read `41b5c3f2c` and recommended accepting it.

## Acceptance criteria

Tests are in `tests/test_validate.py` unless said otherwise.

1. Met: `test_tcw208_an_owner_whose_parents_ledger_is_not_fetched_is_absent` in `tests/work/test_gates.py`.
2. Met: `test_tcw208_an_owner_whose_parents_ledger_is_declared_wrongly_is_not`, in the same file.
3. Met: `test_an_absent_path_with_a_declaration_is_one_problem`, and for the other axes `test_validate_reports_a_store_not_fetched_as_unresolved` in `tests/test_store_provisioning.py`.
4. Met: `test_a_path_that_is_a_file_is_an_error_beside_the_store_not_fetched`, on the three axes.
5. Met: `test_a_malformed_declaration_is_still_an_error`.
6. Met: the reviewer ran it. Exit 3, with the gate's line.
7. Met: `test_tcw208_references_into_a_store_not_fetched_are_unresolved`.
8. Met: `test_tcw208_a_fetched_repository_without_the_folder_is_an_error`, on the three axes.
9. Met: `test_tcw208_a_path_into_a_project_not_here_falls_back_to_the_repository`, on the three axes.

## Records

`tcw.capabilities/cli/validate-a-project` says what is unresolved and what is an error.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference of the branch. Its triggers fire for the linking guide, the setup skill, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** With a `path` into a project that is not here and a `repository` beside it, the run ended with one line and no findings.
- **Accepted, mended.** A `Subject`, a vocabulary reference or a link into a store not fetched still failed a fresh clone.
- **Accepted, mended.** A fetched repository without the declared folder had begun to pass. So had a `path` that cannot be read.
- **Narrowed.** The same for a checkout found as another project of the graph: it may be at another commit, and the store can still be fetched. It stays "not fetched".
- **Accepted, mended.** The web app answered 500 in place of 503 for a parent whose store is not fetched. Mended with TCW-247.
- **Accepted.** Two cases no test covered.
- **Second review, accepted, mended:** a `path` that cannot be read was reported twice with no `repository` beside it; a folder that cannot be listed was not reported; a plain folder in the place of the clone was called the clone; a work item's `blocked-by` into a work store not fetched was a warning. Tests cover these and three cases nothing covered.
- **Second review, not acted on.** A parent whose fetched clone lacks the folder answers 500 in the web app, as every other wrong configuration does.
- **Second review, not part of this change**, and the same on main: `~nosuchuser/x` as a store path ends the run with a traceback; `tcw project new taxonomy` advises a fetch that refuses; a `path` that names a file, and an unknown project in `taxonomy.path`, are each reported twice.
