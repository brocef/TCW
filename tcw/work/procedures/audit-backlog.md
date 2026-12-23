# Auditing unfinished work

Keep the unfinished items relevant, actionable, and in the right project. This
is a review done by an agent, not a `tcw` command. Ask the `work` skill for it;
under any harness, this document is the procedure.

Start with `tcw work list --scope down --json`, which lists every item that has
not ended, in this project and in every project below it. Its `projects` names
each project the audit covers: name every one of them in the report, and report
each one marked `unavailable` as not audited, with the reason it gives, never as
clean. Each item's record carries its `full-id`, and every command below names
the item by it, so the command reads the item from its own project. For each
item, read what it asks for and its comments with `tcw work show <full-id>`, and
whichever of its documents exist: `tcw work path <full-id> spec`,
`tcw work path <full-id> plan`, the newest round in `tcw work path <full-id>
implement`, and `capabilities.yaml` in the folder `tcw work path <full-id>`
prints.

**A change to an item runs in the item's own project.** The commands below that
change an item are written for an item of this project. For an item whose
`owner` is another project, recommend running the same command there, naming
the item by its folder, the last part of its full identifier:
`tcw -C tcw://<owner>.path/ work discard <folder> --reason "…"`.

## The two checklists

Checks are split by **the context they need**, because that is what decides
whether a check can be handed out one item at a time.

### Per item: one item's documents, plus shared reads

- **Already done:** the work shipped elsewhere, or outside the lifecycle.
  Recommend `tcw work discard <full-id> --reason "done in <where>"` once the
  evidence is checked.
- **Outdated:** the spec or plan names files, interfaces, commands or
  capabilities that have since been removed or replaced. Line numbers cited
  in a plan are a common casualty.
- **Wrong project:** the item belongs in another TCW project, or should be
  split across projects. Recommend creating each part in its own project,
  with `tcw -C tcw://<id>.path/ work new "<title>" --parent <full-id>`, and
  discarding this one.
- **Unactionable or too large:** no acceptance criteria, a vague request, no
  clear next step, or work that should be split with
  `tcw work new "<part>" --parent <full-id>`.
- **Blocked with no next action:** blockers that have ended (look each one up
  with `tcw work show <its full identifier>`, which reads it from its own
  project, this one or another), or an outside blocker that names no owner, no
  condition to wait for, and no follow-up.
- **Capability drift:** `capabilities.yaml` lists under `changed:` or
  `removed:` a capability that does not exist, or under `new:` one whose
  wording contradicts the standing records.

"Wrong project" and "capability drift" look like they need the whole set but
do not: each compares one item against a **shared read** (the list of
projects, the capability records) that one agent can do alone.

### Across items: needs the set

- **Duplicate or superseded:** another item, finished or not, covers the same
  work. Recommend discarding the weaker one with a reason naming the other,
  after moving anything useful into it.
- **Missing blockers:** an item states a dependency in prose that was never
  recorded, so the list shows both as equally ready. Fix with
  `tcw work edit <full-id> --blocked-by <ref>`.
- **Tags:** an item with no tags despite matching a registered one, a tag that
  has stopped fitting, or a useful category missing from the registry. Read
  `tcw work tags list` first. Register with `tcw work tags add <tag>` **only**
  for categories that will be reused; apply with
  `tcw work edit <full-id> --tag <tag>`; remove with `--untag <tag>`.

Tags sit here whole: "does this item carry the right tags" reads per item, but
"is a category missing" shows only across items, and a check that does not
split cleanly belongs on this side.

## Running it

Hand out the per-item list: **one subagent per item**, then **one subagent**
for the across-items list. Where subagents are not available, walk the same two
lists in one session; the result is the same, only slower.

**Chain them; do not run both from nothing.** The duplicate check needs to know
what each item is _about_, which means reading every item, the work the
per-item agents just did. So each per-item agent returns its findings **plus**
two lines on what the item is about, and the across-items agent reads those
summaries instead of every item again. It also reads
`tcw work list --scope down --all`, because a duplicate can be finished work,
in any of the projects. It opens an item only when a summary
makes a candidate look real.

Hand out **at most 8 at a time**. Sixty items must not start sixty agents.

The two-line summary is part of what each agent must return: if one leaves it
out or returns something malformed, send that item again or read it yourself.
A bad return must never silently drop an item from the across-items check.

### What every per-item brief must say

- **Read only.** Never change, move or tag anything. Approval belongs to the
  session holding the conversation with the user. Prefer the `backlog-auditor`
  agent where your harness has it, which has no file-editing tools; it still
  needs to run commands to check anything, so say this in the brief either
  way. Without that agent, use any agent without write tools and paste this
  section into its brief. Never skip the audit for want of a named agent.
- **Check against the code; do not summarize the item's prose.** This is where
  the value is. An item claiming a defect is worthless until you check
  whether the defect still exists; the strongest findings come from plans
  whose cited code has moved and from items whose goal another item reached.

## Reporting

Per item, under one heading per project, in the order `projects` gives them:

```
<full-id> | <recommendation> | <severity> | <reason>
  evidence: <specific evidence>
  action: <exact next step or command>
```

**Severity** is one of `critical` · `high` · `medium` · `low`, scored on the
cost of acting on the item _as it stands_, not on how interesting the finding
is. `high` means starting it now would waste real work (a plan whose every
reference has moved). `low` means a touch-up someone will absorb in passing.

An item with nothing wrong still gets a line, `<full-id> | keep as-is | none |
<why it is healthy>`, because "audited, clean" and "not audited" must not look
the same. For the same reason, a project marked `unavailable` gets its heading
and one line saying it was not audited, and why.

Close with the across-items findings and the checks that found nothing: "no
duplicates, no capability drift" is a result worth stating, for the same
reason.

Finally, confirm nothing changed: `tcw work list --scope down --all --json` read
before the audit and after it must match. Every agent here can run commands, so read-only
is a rule honored rather than a wall; check it rather than assume it.

## Asking what to do

This part belongs to the session holding the conversation with the user, never
to a subagent. After the report, ask the `settle-audit` choice about every item
the audit recommends a change to, run as a command of its own:

```sh
tcw work choice settle-audit <full-id>='Discard: done in <where>' <full-id>='Tag: add <tag>' ...
```

It prints the question, the items with their notes, the options this project
offers and the rules for asking. Show them to the user as those rules say, and
do only what each answer allows. When your `tcw` has no such command, ask in
your own words.

- **What follows the `=` is the item's note**: what the audit recommends for
  it, in one line of at most 200 characters. It begins with the kind of change,
  such as "Discard:", "Tag:", "Blocker:", "Split:" or "Rewrite:". When the
  audit recommends several changes to one item, the note names every kind, a
  discard first.
- **Put each note in single quotes, and leave apostrophes out of it.** Notes
  often repeat words other people wrote, and in double quotes the shell would
  run any command standing in them between backquotes or in `$(…)`.
- **Give the items ordered by kind of change**, so that a person can answer for
  one kind in a few words.
- Ask in words about a finding that belongs to no item, such as a tag to
  register.
