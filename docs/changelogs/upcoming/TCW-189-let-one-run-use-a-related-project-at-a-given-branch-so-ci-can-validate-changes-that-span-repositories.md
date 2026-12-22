## Added

- `tcw project provision --branch <id>=<branch>` and `--try-branch <branch>` (TCW-189, GitHub #83). The repository is asked with `git ls-remote --heads`; one that cannot be asked is a failure. One branch is chosen for each clone. A project named by `--branch` that is on this machine is refused before the stores are fetched (`refuse_present` in `tcw/provision.py`), and one the run never came to is a failure at its end.
