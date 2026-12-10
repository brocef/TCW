#!/bin/sh
# A `pre` hook for the move into `plan`: refuse it unless the item's spec has
# an "## Acceptance criteria" section. TCW runs it from the project's folder
# and sets TCW_ITEM_PATH to the item's folder.
#
# A `pre` hook also runs on `tcw work advance --dry-run`, so it only reads.
spec="$TCW_ITEM_PATH/spec/spec.md"
if [ -f "$spec" ] && grep -q '^## Acceptance criteria' "$spec"; then
    exit 0
fi
echo "the spec has no '## Acceptance criteria' section" >&2
exit 1
