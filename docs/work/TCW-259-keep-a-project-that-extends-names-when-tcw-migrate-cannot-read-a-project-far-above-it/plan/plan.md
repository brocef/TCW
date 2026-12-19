# Plan — Keep a project that extends names when tcw migrate cannot read a project far above it

1. `_classify` returns at an unread project only when there is a blocker.
2. `tests/migrate/test_migrate_unread_upstream.py`: criteria 1 and 2, seen to fail on the code before. The existing tests cover 3 and 4.

## Documentation

- The changelog and the release note. The migration guide needs no change: what it says of the order of migrating is true again.
