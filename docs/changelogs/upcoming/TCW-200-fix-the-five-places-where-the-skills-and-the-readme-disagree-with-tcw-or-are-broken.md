## Fixed

- `skills/configure/references/jira.md`, `work.jira.inbox-query`: the
  description no longer says the list offers every ticket the query matches.
  It now names the filters `inbox()` in `tcw/work/jira/tickets.py` applies to
  every ticket, from the default query or `inbox-query`: this Jira project,
  the inbox or request stage's status, no TCW Item, not another TCW project's,
  and no folder already named for the key.
- `README.md`, Pi installation: the Node.js packages a git install brings in
  are described as only rebuilding the web app; TCW, `tcw serve` included,
  needs no Node.js, as the CLI section and `skills/setup/references/install.md`
  already said.
- `skills/configure/references/work.md`: the paragraph about `TCW_SLUG` and
  `TCW_CONFIG_DIR` sat inside the hook variables table, so the `TCW_FORCED`
  and `TCW_REASON` rows displayed as plain text. The paragraph now follows the
  table, unchanged. The "Binding kinds" table is repaired by TCW-196.
- `skills/work/SKILL.md` and `skills/work/references/commands.md`: four
  sentences said an item's folder always starts with a date; they now say the
  date (filesystem) or the ticket key (Jira), as `tcw work rename --help` and
  `docs/guide/work.md` do.
- `skills/configure/SKILL.md`, `skills/configure/references/projects.md`,
  `skills/work/SKILL.md` and `skills/setup/references/project.md`: the four
  copies of the rules on where `tcw project provision` may place a clone, each
  incomplete in a different way, are each replaced by one sentence (report a
  refusal, do not retry, offer the ways past it) and a link to
  `docs/guide/multi-repo.md#where-a-clone-may-be-placed`.
