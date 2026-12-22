## Fixed

- `tcw work new` and `tcw work edit`, with `--blocked-by` or `--parent`, and `tcw work list --parent`, run in a project that keeps its work in files, accept an item of a Jira-mode project whose `work.jira` is undecided because a parent is not on this machine (TCW-131). They exited 7. `existing_item` answers from the item's folder, as `tcw validate` does, and returns the identifier alone. A Jira-mode active project still exits 7, before any request. `--unblocked-by` opens no project for a full identifier, so the same reference can be removed again.
