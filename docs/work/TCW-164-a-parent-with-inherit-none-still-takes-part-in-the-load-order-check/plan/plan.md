# Plan — Leave a parent that passes nothing out of a load-order conflict

One agent, on one branch with the other three of TCW-258, 164, 136 and 121. The numbers after a step are the criteria it covers.

## Steps

1. **The order (1 to 6).** `tcw/store/base.py`. Tests beside those of the load order, on links alone, and one with folders through `tcw validate`.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-164-a-parent-with-inherit-none-still-takes-part-in-the-load-order-check.md` and `docs/release-notes/upcoming/TCW-164-a-parent-with-inherit-none-still-takes-part-in-the-load-order-check.md`: a user sees the change.
- `docs/guide/multi-repo.md`, one sentence at `inherit: none`, and the capability's record.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
