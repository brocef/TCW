# Implement round 1 — Say why a store below a closed folder cannot be read, and let no rename pass over it

## What was done

On the branch `fix/parents-and-closed`, with TCW-121, 136 and 258 together, and TCW-164 on `fix/load-order-none` on top of it.

- `_closed_checkout` in `tcw/store/fs.py` finds the closed folder on the way to a store in a declared repository: a connected project's checkout, or the fetched clone. `resolve_store` gives it as the reason, and `closed_stores` as a store a rename may not pass over.
- `placed_checkouts` in `tcw/store/project.py` gives the folders where `checkout_of` would have found a checkout of a repository, were every folder open.
- `_taxonomy_failure` and `_file_findings` in `tcw/validate.py` say a closed link and a folder whose files cannot be opened once.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both.

On the code before this change, 19 cases of `tests/test_closed_folders.py` fail. Ten cases, for the five points of the second review, fail on the code that review read. All pass now.

## What the plan or the spec got wrong

The spec said "the folder of a project this machine has for that repository". A project only a manifest lists, and nothing connects, supplies no store even when it is open, so a closed one must stop nothing. A test found that false refusal. The review found another: an entry that a personal manifest or `TCW_PROJECT_<ID>` overrules. A second round found that the folder was worked out by rules of its own; it is now the one where the store would be found. And TCW-208 had decided that a clone below a closed folder is `unresolved`, which the spec now says.

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
