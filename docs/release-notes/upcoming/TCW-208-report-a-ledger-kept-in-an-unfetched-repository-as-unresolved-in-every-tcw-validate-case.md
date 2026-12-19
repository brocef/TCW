## Improvements

- **`tcw validate` passes in a fresh clone.** When your project keeps its taxonomy, capabilities or work in another repository that has not been fetched, `tcw validate` now lists it as "unresolved", with the command that fetches it, and exits 0. If a script relied on the failure to notice a store that was not fetched, run `tcw project provision` first, or look for "unresolved" in the output. A repository that has been fetched and does not hold the folder you declared is reported as an error that names the setting to correct.

## Fixes

- On Python 3.11 and 3.12, `tcw validate` no longer stops with "Permission denied" when a configured store path lies in a folder you may not read. It reports the path as an error and goes on with its other checks.
- `tcw validate` now reports your `docs/taxonomy`, `docs/capabilities` or `docs/work` folder as an error when you may not read it, and `tcw project convert-records` refuses to run. On newer Pythons both acted as if the folder were not there.
