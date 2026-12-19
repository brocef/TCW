## Fixes

- After `tcw migrate`, references to the terms and capabilities of a parent's parent resolve also when that project is not next to yours. `tcw validate` used to say that it is "not on this machine".
- `tcw migrate`, run in a git worktree, could write a wrong path for another project in `.tcw/tcw-manifest.yaml`. The path is now right in the worktree and after you merge the branch.
