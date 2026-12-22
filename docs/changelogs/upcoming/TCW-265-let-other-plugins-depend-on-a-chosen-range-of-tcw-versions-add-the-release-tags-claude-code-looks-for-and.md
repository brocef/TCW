## Added

- `scripts/cut_version.py` makes a second tag on the release commit, `tcw--v<version>`, which Claude Code resolves a dependent plugin's version range against (TCW-265). It refuses a cut whose tags are there already before it changes anything, and prints a push command that names both tags, since GitHub starts no workflow when more than three tags are pushed at once.
- `docs/guide/depend-on-tcw.md`, for authors of plugins that depend on TCW.

## Fixed

- `scripts/cut_version.py` refuses a version with a leading zero, such as `04.5.0`, and writes the files it changes with the line endings git keeps, so a cut on Windows no longer draws git's warnings.
