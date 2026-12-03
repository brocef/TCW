# Plan — A guide to using TCW from an AI harness, and a shorter README

1. Write `docs/guide/ai-harness.md`, and add it to the lists of guides that
   tests keep.
2. Shorten `README.md` section by section, comparing each with its guide.
3. Delete `docs/superpowers/` and the references to it in `README.md` and
   `tests/test_documented_cli_surface.py`.
4. Documentation entries: the README's description in `.tcw/tcw-config.yaml`,
   a release note, and a changelog entry.
5. Run the document tests, then the full suite.
