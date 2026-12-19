## Fixed

- `tcw migrate` reads the manifests of a related project that is already migrated by the rule TCW 4 uses, now one function (`manifest_entries` in `tcw/store/project.py`): neither manifest when one has a problem, and no personal one with `TCW_NO_PERSONAL_CONFIG`. Where TCW 4 would fail the lookup for such a problem, the run stops with B5 and names the file (TCW-218).
- `tcw migrate` writes the active project's own entry for a project when a manifest TCW 4 reads before its search has a problem, as it does when that manifest places the project elsewhere. A personal manifest with any problem, a repeated key included, stops the entry for a TCW 3 clone with B3, which names the problem.
