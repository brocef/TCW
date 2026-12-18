## Changed

- `tcw validate` reports one of the project's own stores that is declared in a repository not fetched here (`StoreNotProvisioned`) as `unresolved` and not as an error, for all three axes (TCW-208). Every other failure to open a store is still an error.

## Fixed

- `tcw validate` reports a `work.path` that cannot be used beside a work store that opens elsewhere or has not been fetched, as it does for taxonomy and capabilities (TCW-208).
- An entry of an item's `capabilities.yaml` whose owner inherits from a project that is here, and whose ledger is in a repository not fetched here, is `unresolved` in `tcw validate` (TCW-208). `InheritedUnavailable.absent` says whether what is not available is not on this machine; `ProjectRegistry.unavailable` takes the store's error (`store_error`) in place of its text. The records gate still refuses what it could not check.
