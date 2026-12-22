# Audit: docs/guide/jira.md

Reports read: `configuration.md` and `depend-on-tcw.md`. The others did not
exist yet. No tests were run and Jira was not contacted.

## 1. Verdict

The guide is about halfway to the pattern. The part for people outside
engineering is well titled and should stay in ordinary words. The part for
engineers is a flat list of thirteen top-level sections, mostly phrases rather
than nouns, and four of them wholly or partly repeat text another document owns
or already covers. Most of the improvement comes from grouping and cutting.

**Where the two audiences conflict with the noun-title rule.** Three places:

- "Following progress" and "What the request missed" explain rather than
  instruct, so the rule would give "Lifecycle Stages" and "Postmortem". A
  requester knows neither word. Keep ordinary words, in sentence case, for
  everything under "For people outside engineering".
- "Who owns what" is read by both audiences, before they part. Its registered
  source would be `tcw.taxonomy/jira-work-backend`, but "backend" means nothing
  to a requester, and "Ownership" would suggest `tcw.taxonomy/owning-project`,
  a different idea. Use a noun title in ordinary words.
- Everything after that part can use TCW's terms and Title Case.

## 2. Every section

"Ref" is `skills/configure/references/`.

| Line | Current title | Kind | Proposed title | From | Action |
| --- | --- | --- | --- | --- | --- |
| 43 | Who owns what | explains | Jira and Repository Responsibilities | none, on purpose (see above) | rename and split: keep the table; lines 57-73, on the folder and its file, become Item Folders in Jira Mode |
| 76 | For people outside engineering | grouping | For people outside engineering | none | keep |
| 78 | Writing a ticket | instructs | Writing a ticket | none | keep |
| 102 | Following progress | explains | Following progress | none, on purpose | keep |
| 109 | Accepting or rejecting the work | instructs | Accepting or rejecting the work | none | keep |
| 123 | A ticket that will not be worked on | explains | A ticket that will not be worked on | none, on purpose; the engineers' word is `tcw.taxonomy/work-inbox` | keep |
| 129 | What the request missed | explains | Feedback on a finished request | none, on purpose; the stage is `postmortem` | rename: the old title does not say when this happens or that it is a comment |
| 136 | Setting up | both, mainly instructs | Setting up the Jira backend, with "Connecting a project to Jira" under it | `tcw.taxonomy/jira-work-backend` | rename; becomes the parent of the setup group, and its present text becomes the first child |
| 200 | Settings a parent passes down | explains | Inherited Jira Settings | Inheritance (NEW, from the brief); `tcw.capabilities/cli/inherit-configuration-from-parents` | rename and cut: lines 202-211 and 230-243 repeat `configuration.md`. Keep 213-223 (what is never inherited) and link for the rest |
| 245 | Stages and statuses | explains | Stage Mapping | Stage Mapping (NEW) | rename, nest under setup, cut 250-260 (below) |
| 268 | Checking the workflow | both, mainly explains | Checking the Jira setup | `tcw.capabilities/work/check-a-jira-project-against-the-stage-mapping` | rename, nest, cut. It checks fields, screens and item folders too, so "workflow" is too narrow |
| 306 | Adopting tickets | both, mainly instructs | Adopting tickets | Adoption (NEW); `tcw.capabilities/work/adopt-a-jira-ticket` | keep, nest |
| 338 | QA on the ticket | instructs | Moving an item out of QA | none | rename, nest: "Accepting or rejecting the work" already covers QA for people; this is the command side |
| 352 | What each command changes on a ticket | explains | Ticket Changes by Command | none | rename, nest |
| 372 | Moving and renaming an item | explains | Ticket Changes on Move and Rename | `tcw.capabilities/work/move-a-work-item`, `tcw.capabilities/work/rename-a-work-item` | rename; becomes a sibling, since it was an only child |
| 393 | Parents and blockers Jira cannot link | explains | Parents and Blockers Jira Cannot Link | none; blockers are `tcw.capabilities/work/manage-blocking-relations` | keep the words, use Title Case, nest |
| 414 | Working on another project's items | instructs | (none) | `tcw.taxonomy/owning-project` | merge into `multi-repo.md`, "Changing another project's objects"; leave one sentence and a link in Ticket Changes by Command |
| 447 | Several projects in one Jira project | explains | Shared Jira Projects | none | rename, nest under setup |
| 460 | Tickets that still hold a TCW 3.x value | explains | Migration of TCW 3.x Tickets | `tcw.taxonomy/migration` | rename and cut to the symptom, the command and a link |
| 481 | What needs the network | explains | Network Access | none | rename |
| 504 | Names of people | explains | (none) | none; `tcw.taxonomy/user-identity` does not fit, since it means the person running the command | merge into `cli.md`, "What a work item's record adds": it is about the keys of `--json` |
| 510 | Limits | explains | Limits | none | keep |

Rows: 22, matching the 22 entries of the contents list.

**The cuts, and who owns the text**

- **Lines 250-260**, how a transition is chosen: `docs/development/documentation.md:211`
  gives this to Ref `jira.md#stages-and-statuses`, which already states all of
  it. Keep one sentence and a link. Lines 262-266 (moving a ticket by hand, and
  a ticket with no stage) stay.
- **Lines 270-282**, what plain `tcw validate` checks: mostly repeated at
  `linking-and-validation.md:344-353`. Move the two details found only here
  (the ticket key must match the folder's, and a recorded parent or blocker
  that names a ticket on this site is an error) there, then link. The
  `--remote` part stays, because `documentation.md:212` gives it to this guide.
- **Lines 230-243**, a missing parent: `configuration.md:318-368` covers it,
  the Jira case included. The configuration audit proposes "Missing Parents"
  as that section's title. Keep one sentence and a link.
- **Lines 414-445**, another project's items: `multi-repo.md:435-485` and
  `work.md:647-659` both say it already. Only the paragraph on the 3.x `jira`
  block (436-440) is particular to Jira; move it to the 3.x section.
- **Lines 460-479**, 3.x tickets: the 3.x to 4.0 migration guide, from line
  434, covers this more fully, and adds a warning missing here: converting the
  tickets hides them from everyone still using 3.x. The short version should
  repeat that warning.

## 3. Proposed table of contents

```text
# Using TCW with Jira
## Jira and Repository Responsibilities
## For people outside engineering
### Writing a ticket
### Following progress
### Accepting or rejecting the work
### A ticket that will not be worked on
### Feedback on a finished request
## Setting up the Jira backend
### Connecting a project to Jira
### Stage Mapping
### Checking the Jira setup
### Inherited Jira Settings
### Shared Jira Projects
## Work Items and Their Tickets
### Item Folders in Jira Mode
### Adopting tickets
### Moving an item out of QA
### Ticket Changes by Command
### Ticket Changes on Move and Rename
### Parents and Blockers Jira Cannot Link
## Network Access
## Migration of TCW 3.x Tickets
## Limits
```

Fifteen top-level sections become seven. No `####` earns its place. A single
"For engineers and agents" parent was considered and rejected: it would push
every section one level down without telling the reader anything. One sentence
in the introduction can say that everything after "For people outside
engineering" is for engineers and agents.

## 4. Entries to add, change or delete

**Add**

- **Stage Mapping** (Vocabulary; relates to `work-item/lifecycle-stage` and
  `jira-work-backend`): "Which Jira status stands for each enabled stage of a
  project's work items, one status to one stage, so that a ticket's status is
  its item's stage." The guide (line 453) and a capability's name already use
  the phrase, and nothing defines it.
- **Adoption** (Vocabulary; relates to `work-item`, `work-inbox` and
  `jira-work-backend`): "Making an existing Jira ticket a work item: its two
  TCW fields are filled in, its folder is written, and it moves to the
  `request` stage." It is a distinct step that filesystem projects do not have,
  and `cli.md`, `work.md`, `configuration.md` and `web-viewer.md` all rely on it.

**Change**

- `tcw.taxonomy/work-item/transition`: it means a change of an item's stage.
  Jira uses the same word for a move its workflow offers, and this guide uses
  only Jira's meaning. Add: "Jira's own transitions are the workflow moves
  that carry one out." Do not delete it: two skill terms and
  `tcw.capabilities/work/discard-a-work-item` link to it.
- `tcw.taxonomy/work-inbox`: "by delegation from another project" reads like
  the 3.x feature that `multi-repo.md:808-815` says is gone, and the entry
  does not say that a Jira project keeps no items at `inbox`, only tickets
  waiting for adoption (`work.md:475-479`). Reword both.
- `tcw.taxonomy/jira-work-backend`: replace "maps each stage to one Jira
  status" with the new term, and replace "technical record" (see section 5).
- `tcw.capabilities/work/adopt-a-jira-ticket`: add Adoption to its Subject.
- `tcw.capabilities/work/check-a-jira-project-against-the-stage-mapping`: add
  Stage Mapping to its Subject.

**Delete:** none proposed. I searched `docs/taxonomy` and `docs/capabilities`
for links to `jira-work-backend`, `work-item/transition`, `work-inbox` and
`user-identity`; all four are used. I did not check other terms.

**No entry proposed** for "ticket" and "status", which are Jira's own words; for
"recorded reference", which is only a parent or blocker stored in the state
file; or for a shared Jira project.

## 5. Body wording

1. **250-260, 285-287, 364, 491, 519-520**: "transition" always means Jira's,
   while the registered term means a stage change. Write "Jira transition".
2. **65, 68**: "item file" is the registered **state file**, named correctly at
   line 61.
3. **185, 225**: "override variable" is the registered **environment
   override**. `configuration.md` uses the registered name and Ref
   `personal.md` does not, so the two should be settled together.
4. **186**: "your personal file" should tie to **personal configuration**.
5. **202-209**: "takes its settings from a parent" should use **inherits** and
   Inheritance.
6. **308**: "adopted" is defined in passing; use the Adoption definition.
7. **247**: use Stage Mapping where the idea is introduced, not first at 453.
8. **416-430**: "the project it is run in" stands in for **owning project**.
   This goes away if the section is merged.
9. **11-16**: defines full identifier and id-path again. `cli.md` and
   `linking-and-validation.md` own that; one sentence and a link is enough.
10. **107**: "the engineer" may be an agent; line 118 says "agent". Say
    "whoever does the work next".

**The word "record".** No proposed title contains it.

- As a noun for ledger entries: 51 ("declared record changes"), 280 and 293
  ("the records ... declares"). These are the hard ones. "Taxonomy entries and
  capabilities" works but is long.
- As a noun for something else: 63 ("the technical record"), 274 ("a record
  folder for a stage Jira keeps"), 340 ("the `qa` stage's record"). Easy to
  replace: "documents", "a document folder", "the qa decision".
- As a verb, in its ordinary sense: 119, 263, 277-278, 343, 399, 403, 406, 410,
  491 and 533. These can stay. Line 403 is the command's own output, so changing
  it would be a code change.

## 6. Links that would break

Searched the repository except node_modules, .git and .venv.

| From | Heading | Point it at |
| --- | --- | --- |
| `docs/guide/work.md:671` | Checking the workflow | Checking the Jira setup |
| `docs/guide/linking-and-validation.md:174` | Checking the workflow | Checking the Jira setup |
| `docs/development/documentation.md:211` | Stages and statuses | Stage Mapping |
| `docs/development/documentation.md:212` | Checking the workflow | Checking the Jira setup |
| `docs/guide/jira.md:53` | Parents and blockers Jira cannot link | unchanged: a change of capitals does not change the link |
| `docs/guide/jira.md:290` | Tickets that still hold a TCW 3.x value | Migration of TCW 3.x Tickets |
| `docs/guide/jira.md:20-41` | the contents list | rewrite |

- **Links to the guide as a whole that rely on text being moved or cut:**
  `multi-repo.md:381` sends readers here for a missing parent's Jira settings;
  point it at `configuration.md` instead. `web-viewer.md:269` (how a wider
  scope is read) and `multi-repo.md:485` (how a blocker appears in Jira) still
  work, and could now name Shared Jira Projects and Parents and Blockers Jira
  Cannot Link.
- **The other way round:** line 334 links to the git example in
  `configuration.md`, which that audit proposes to rename.
- `README.md:445` describes this guide's contents in words, with no heading link.
- The matches in `docs/development/history/` and `docs/work/` for
  `jira.md#no-such-heading` are deliberate examples of a broken link.
- I searched `tests/*.py` for this guide's name and for "Stages and statuses":
  the tests found name the file, not a heading. The link test
  (`tests/test_documentation_layout.py`) will catch any link missed.

## 7. Questions for the user

1. **May the part for people outside engineering stay in ordinary words, even
   where a section explains rather than instructs?** Recommendation: yes. It
   affects "Following progress", "A ticket that will not be worked on" and
   "Feedback on a finished request".
2. **Should this guide lose the text other documents own or already cover?**
   Recommendation: yes. The cost is that an engineer follows a link for how a
   Jira transition is chosen, for a missing parent, and for `tcw -C`.
3. **Should Adoption be registered, or only Stage Mapping?** Recommendation:
   both. If only one, Stage Mapping, because a title depends on it.
