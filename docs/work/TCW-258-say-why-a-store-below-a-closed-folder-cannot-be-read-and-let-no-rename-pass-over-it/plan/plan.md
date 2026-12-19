# Plan — Say why a store below a closed folder cannot be read, and let no rename pass over it

One agent, on one branch with the other three of TCW-258, 164, 136 and 121. The numbers after a step are the criteria it covers.

## Steps

1. **The clone (1 to 4).** `tcw/store/fs.py`: `resolve_store` and `closed_stores`. Tests in `tests/test_closed_folders.py`, on both Python versions, since 3.12 raises where 3.14 answers no.
2. **validate (5, 6).** `tcw/validate.py`: `_taxonomy_failure` and `_file_findings`. Tests in the same file.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-258-say-why-a-store-below-a-closed-folder-cannot-be-read-and-let-no-rename-pass-over-it.md` and `docs/release-notes/upcoming/TCW-258-say-why-a-store-below-a-closed-folder-cannot-be-read-and-let-no-rename-pass-over-it.md`: a user sees the change.
- No guide names these cases.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
