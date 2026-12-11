## Changed

- The built-in `documentation-sync` procedure no longer quotes the wording of TCW's own `Skill-Driven-Component` documentation entry; it names the trigger and says in a few words what it is for.

## Internal

- `link_problems` in `tests/test_docs_describe_3_0.py` checks the `#heading` part of every link into a Markdown file, not only links into the documents that file scans. This covers links into the skills, agent definitions, `CONTRIBUTING.md`, `docs/development/` and `docs/upgrading/`.
- The 2.x-vocabulary, command and link scans of `tests/test_docs_describe_3_0.py` read every guide (`web-viewer.md` included) and every Markdown file under `skills/` and `agents/`: 47 files, up from 20.
- New `tests/test_one_owner_per_fact.py`: fails when a paragraph of a skill shares most of its five-word runs with a paragraph of a guide, the README or another skill (score 0.8 or more). Known copies are listed in `ALLOWED` with their reasons, and an entry that no longer matches fails, so the list cannot go stale.
- New `tests/test_markdown_tables.py`: fails when a paragraph is placed in the middle of a Markdown table, in any Markdown file outside `docs/work/`.
- `docs/development/documentation.md` gains "Who owns each kind of fact": the ownership rules, which side owns each part of the configuration reference, and the checks above.
- The `Skill-Driven-Component`, `Guide-Topic-Change`, `Jira-Change`, `Configuration-Key-Change` and `Documentation-Layout-Change` documentation entries in `.tcw/tcw-config.yaml` ask for a link to a fact's owner rather than a copy, and name where the ownership rules are.
