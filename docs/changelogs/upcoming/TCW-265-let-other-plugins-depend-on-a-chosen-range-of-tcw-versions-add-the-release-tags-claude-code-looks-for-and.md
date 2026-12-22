## Added

- `scripts/cut_version.py` makes a second tag on the release commit, `tcw--v<version>`, which Claude Code resolves a dependent plugin's version range against (TCW-265). It refuses a cut whose tags are there already before it changes anything, and prints a push command that names both tags, since GitHub starts no workflow when more than three tags are pushed at once.
- `docs/guide/depend-on-tcw.md`, for authors of plugins that depend on TCW.
