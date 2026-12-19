## Fixes

- `tcw work advance --force` to `qa` or `completed` now also checks the capabilities and taxonomy terms the item says it changed, and records on the item when that check failed. Before, a move that skipped `review` skipped the check without a word. Reopening a discarded item straight into `qa` or `completed` runs the check too, and needs `--force` when it fails.
