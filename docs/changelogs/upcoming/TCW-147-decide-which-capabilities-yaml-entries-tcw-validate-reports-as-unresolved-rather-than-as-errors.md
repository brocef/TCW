## Changed

- `tcw validate` (the full run and the check of one item run after a write)
  and `tcw validate --remote` report a `capabilities.yaml` entry that could
  not be checked because what it needs is not on this machine as
  `unresolved` instead of `error`: a project that is not here (`Unreachable`,
  or a term lookup answering `UNRESOLVED`), a ledger whose repository is not
  provisioned (`StoreNotProvisioned`), or a project the ledger inherits from
  that is not here (`InheritedUnavailable` with `reason == "missing"`). An
  `InheritedUnavailable` whose reason is `"unreadable"` or `"store"`, an entry
  naming a project that keeps no ledger, and a ledger that cannot be read
  stay errors.
- `tcw/work/gates.py`: `Unchecked` gains `absent: bool` and
  `cause: Exception | None`; `_unchecked_from(error)` builds the answer for a
  caught exception and decides `absent`; `_UncheckedProblem` carries
  `absent`; new `problem_level(problem)` is the one classification the three
  callers (`tcw/validate.py`, twice, and `tcw/work/jira/remote.py`) use. The
  records gate and `tcw capabilities drift` are unchanged: every
  could-not-check answer still stops the move out of `implement`.
- `route_capability_path` takes `own_problem`, and `ledger_reader` takes
  `own_problem` and `taxonomy_problem`; `_open_or_reason` returns the
  exception rather than its text.

## Fixed

- `project_reader` no longer discards why the project's own capabilities
  ledger or taxonomy could not be opened: an entry naming the item's own
  project whose store is declared in a repository not provisioned here now
  gives the store's own "has not been provisioned here" reason, not "keeps no
  capabilities ledger" (or "keeps no taxonomy").
