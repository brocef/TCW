## Fixes

- The `configure` skill now says correctly which Jira tickets
  `tcw work tickets list` offers when a project sets its own query in
  `work.jira.inbox-query`: the query adds tickets, but the list still shows
  only tickets that `tcw work tickets adopt` would accept.
- The README no longer suggests that the web app or TCW needs Node.js. The
  Node.js packages a Pi git install brings in are used only to rebuild the web
  app from its sources; `tcw serve` runs on Python alone.
- In the `configure` skill's reference on work settings, the table of
  variables a stage hook receives now shows `TCW_FORCED` and `TCW_REASON` as
  part of the table instead of as loose lines of text.
- The `work` skill now says that an item's folder starts with its date when
  items are kept in files, or with its ticket key when they are kept in Jira;
  it used to say it always starts with a date.
- The `configure`, `work` and `setup` skills now point to the guide's section
  "Where a clone may be placed" for where `tcw project provision` may put a
  copy of a related project, instead of each keeping its own shorter list of
  the rules, which had become incomplete in different ways.
