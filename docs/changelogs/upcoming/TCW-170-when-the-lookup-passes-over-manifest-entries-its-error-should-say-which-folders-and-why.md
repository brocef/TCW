## Fixed

- An error about a project that is not found names each manifest entry the lookup passed over, with its folder and the reason, where it said "no manifest lists it" (TCW-170, `_answer` in `tcw/store/project.py`). In a linked worktree, an error about an entry's folder also names the checkout the path lands on when that was not read because none of its remotes names the entry's repository (`_landing_note`).
