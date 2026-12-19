## Changed

- `tcw migrate` prints one `B18` line for each git rule that would ignore files it is to write, with every file and every line to add, and not one line for each file (TCW-162, `ignored_blockers` in `tcw/migrate/plan.py`).
