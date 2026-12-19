## Added

- A warning when two manifests of other projects, equally near, place one project at two folders that both hold it. The registry records it (`_warn_two_places` in `tcw/store/project.py`), and `tcw validate` prints it. It names the manifest of the active project as the place to settle it, since every lookup of the family reads that one. Which folder is used does not change (TCW-167).
- With `TCW_NO_PERSONAL_CONFIG` set, this warning and the error for a search that disagrees with a manifest name the shared manifest, the one such a run reads.
