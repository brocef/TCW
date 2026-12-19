# Plan — Name the place that set the Jira credentials' variable names

One agent, on the branch `fix/lookup-messages`, which holds TCW-149, 162, 170, 172, 173, 187 and 257. The numbers after a step are the criteria it covers.

## Steps

1. **The settings (1 to 4).** `tcw/work/jira/config.py`, `tcw/config.py`, `tcw/work/jira/client.py`, and the same words in `tests/work/jira/fake.py`. Tests in `tests/work/jira/test_jira_errors.py`.
2. **Migrate (5).** `tcw/migrate/jira.py`. A test in `tests/migrate/`.
3. **The whole suite**, as CI runs it, with bare `pytest`.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-149-the-jira-credentials-error-always-names-tcw-tcw-config-yaml-whichever-layer-set-the-names.md` and `docs/release-notes/upcoming/TCW-149-the-jira-credentials-error-always-names-tcw-tcw-config-yaml-whichever-layer-set-the-names.md`. It is a fix a user can see, so both files are written.
- `docs/guide/jira.md`: one sentence after the example.
- No other entry fires: no configuration key, skill or example changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
