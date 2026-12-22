# Plan — Release tags other plugins can use, and a guide for their authors

1. `scripts/cut_version.py`: `PLUGIN_TAG` beside `VERSION_FILES`, both tags in `main`, the refusal before anything is touched, the push command. `tests/test_cut_version.py`: the tests the spec names. Proof: that file passes, and each new test fails without its part.
2. `.github/workflows/release.yml`: its opening comment names the push command. No behavior changes.
3. `docs/guide/depend-on-tcw.md`, with the command samples tried first in a separate Claude Code configuration folder.

## Documentation Sync

4. `README.md`: a line in the installation section, a row in the list of guides.
5. `CONTRIBUTING.md`, `AGENTS.md`, `docs/development/releasing.md`: two tags, the push command, and adding work to a version that is not pushed.
6. `skills/documentation-sync/references/cut-version.md`: move every tag the cut made.
7. `docs/development/use-cases.md`, S-9.
8. The capability record `plugin/depend-on-tcw-from-another-plugin`.
9. Release note and changelog entries. `docs/development/documentation.md` needs nothing: its `docs/guide/**` row covers the new file.

## Verification

- Acceptance criterion 6, by hand with Claude Code, in a configuration folder of its own.
