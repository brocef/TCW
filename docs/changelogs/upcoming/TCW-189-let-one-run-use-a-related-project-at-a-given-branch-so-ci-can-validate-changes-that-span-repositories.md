## Added

- `tcw project provision --branch <id>=<branch>` and `--try-branch <branch>` (TCW-189, GitHub #83). The clone is made with `--no-checkout`, and the branch is looked up in it (`_check_out_branch` in `tcw/store/fs.py`), so the repository is contacted once. One branch is chosen for each clone. A project named by `--branch` that is on this machine is refused before the stores are fetched (`refuse_present` in `tcw/provision.py`), and one the run never came to is a failure at its end.
