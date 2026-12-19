## Added

- A warning when two manifests of other projects, equally near, place one project at two folders that both hold it. The registry records it (`_warn_two_places` in `tcw/store/project.py`), and `tcw validate` prints it. Which folder is used does not change (TCW-167).
