## Changed

- `tcw validate` reports one of the project's own stores that is declared in a repository not fetched here (`StoreNotProvisioned`) as `unresolved` and not as an error, for all three axes (TCW-208). Every other failure to open a store is still an error.
- A lookup of an object in a store that has not been fetched answers `unresolved` in place of raising (`Locator.read`, `Locator.exists`, `Outcome.project_here`), so a capability's `Subject` and `Feature`, a term's references and `tcw://` links into such a store are `unresolved` in `tcw validate` (TCW-208). So are a work item's `parent` and `blocked-by` (`NOT_FETCHED` in `tcw/work/references.py`), which were a warning that advised running `tcw validate` in that project.
- `resolve_store` raises `StoreDeclarationError`, and no longer `StoreNotProvisioned`, when the declared repository has been fetched and has no folder at `repository.path` (TCW-208). The old message named `tcw project provision`, which refuses that clone. It says so separately when the folder there is not a clone.

## Fixed

- `tcw validate` reports a `work.path` that cannot be used beside a work store that opens elsewhere or has not been fetched, as it does for taxonomy and capabilities (TCW-208).
- `tcw validate` reports a store `path` whose folder cannot be listed, for all three axes; it said nothing, and on Python 3.11 and 3.12 the run stopped with "Permission denied" (TCW-208). The readers of a store test its own location, and the checkout it is fetched into, with `_is_dir`, `_exists` and `_is_file` of `tcw/store/project.py`, which answer alike on every Python.
- `tcw validate` reports a store at its default `docs/<component>` that the user may not read, and `tcw project convert-records` refuses to convert one (TCW-208). On Python 3.14 both took it for a project without that store: the first reported nothing, and the second recorded a conversion of records it had not seen.
- `tcw validate` no longer stops with one line when a taxonomy or capabilities `path` is an address into a project that is not here and the store also declares a `repository` (TCW-208).
- An entry of an item's `capabilities.yaml` whose owner inherits from a project that is here, and whose ledger is in a repository not fetched here, is `unresolved` in `tcw validate` (TCW-208). `InheritedUnavailable.absent` says whether what is not available is not on this machine; `ProjectRegistry.unavailable` takes the store's error (`store_error`) in place of its text. The records gate still refuses what it could not check.
