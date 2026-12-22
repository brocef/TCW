# Audit: docs/guide/web-viewer.md

## 1. Verdict

The guide is some way from the pattern. It has two levels already, but most
titles are sentences or clauses ("The records are the command line's"), one
heading holds seven unlike subsections while the long editing section has only
one, and running the server has no heading at all. The registered terms and
capabilities cover almost everything the guide explains, so no new term is
needed. The guide's own title, and the name used around it, should change to
"local web app".

### One name: "local web app"

I recommend **local web app** in prose and **Local Web App** as the title. It
is the registered term (`tcw.taxonomy/local-web-app`), all five `web`
capabilities already use it in their name or description, and so does the README
section. "Viewer" is also inaccurate: the app edits and creates objects. After
the first mention, "the web app" or "the app" is fine.

I searched README.md, CONTRIBUTING.md, AGENTS.md, docs/guide, docs/taxonomy,
docs/capabilities, docs/development (not history), skills, agents, tcw, web,
scripts and tests. Text a user or agent reads that says something else:

| Where | What it says |
| --- | --- |
| docs/guide/web-viewer.md:1 | "The local web viewer" (title) |
| README.md:437, README.md:451 | "The local web viewer" (link text) |
| docs/guide/linking-and-validation.md:125 | "the local web viewer" (link text) |
| docs/guide/taxonomy-and-capabilities.md:769 | "The web app" used as the guide's title |
| docs/guide/jira.md:411, 457 | "the web viewer" |
| docs/guide/cli.md:151 | "the web viewer" |
| tcw/cli.py:521-522 (`tcw serve --help`) | "serve a local web viewer", "what the viewer saves" |
| tcw/serve/server.py:276 (error message) | "the web viewer listens on ... only" |
| tcw/taxonomy/procedures/create.md:22 and tcw/capabilities/procedures/create.md:24 | "the `tcw serve` viewer" |
| docs/capabilities/web/editing/description.md:44-45 | "the viewer's message", "only the viewer does" |
| docs/capabilities/capabilities/configure-the-capabilities-store-location/description.md:4 and docs/capabilities/taxonomy/configure-the-taxonomy-store-location/description.md:4 | "the web viewer" |
| docs/capabilities/web/choose-a-theme (its name) | "the web interface", a third name |
| skills/setup/references/install.md:79 | "the viewer" |
| docs/development/use-cases.md:692 | "the web viewer" |

Comments and docstrings also say "viewer" (tcw/refs.py, tcw/work/cli.py,
tcw/work/record.py, tcw/work/jira/tickets.py, tcw/store/base.py,
tcw/store/fs.py, several files in tcw/serve/, some client files, and tests).
Nobody using TCW reads those; change them when the file is next edited. Leave
old changelogs, release notes and work item folders alone.

"viewer" in skills/capabilities/SKILL.md:18, skills/taxonomy/SKILL.md:73,
README.md:283 and linking-and-validation.md:124 is not clearly this app (the
last two mean any file or Markdown viewer). Leave those.

## 2. Every section

15 headings, `##` and deeper, Contents left out.

| Current title | Explains, instructs or both | Proposed title | Term or capability | Action |
| --- | --- | --- | --- | --- |
| The project served, and the others it can show | explains | Scope and Other Projects | `tcw.taxonomy/scope`, `tcw.taxonomy/project` | rename; move after Views; split, because unreadable content becomes its own section |
| The scope control and the project filter | explains | Scope Control and Project Filter | `tcw.taxonomy/scope`, whose description names both controls | rename |
| What the app shows of a capability across projects | explains | Capability Status by Project | `tcw.taxonomy/capability/status`; `tcw.capabilities/capabilities/see-each-projects-status-for-a-capability` | rename; take in lines 127-129 on an inherited status, now under "Following links" |
| Another project's objects are read-only | both; mainly explains | Read-Only Objects of Other Projects | `tcw.taxonomy/owning-project`; `tcw.capabilities/cli/change-objects-only-in-the-project-that-owns-them` | rename |
| Following links between projects | explains | Links Between Projects | `tcw.taxonomy/tcw-address`; `tcw.capabilities/cli/reference-a-tcw-object` | rename; take in lines 201-202, which repeat it |
| When another project cannot be read | explains | Unavailable Projects | `tcw.taxonomy/project`; "unavailable" is the word the command line prints | rename; move under a new parent, Unavailable Content |
| When part of the page cannot be read | explains | Partial Pages, and Missing Parents | `tcw.capabilities/web` ("marked partial"); `tcw.taxonomy/parent-link` | split at line 151; move under Unavailable Content |
| The records are the command line's | explains | none | none | merge: one sentence at the end of Scope Control and Project Filter |
| What you can read | explains | Views | `tcw.capabilities/web` | rename; split its list into subsections |
| What you can edit and create | both; mainly explains | Editing and creating objects | `tcw.capabilities/web/editing` | rename; split its list into subsections |
| No lifecycle moves | both; mainly explains | Transitions | `tcw.taxonomy/work-item/transition` | rename |
| When the work is kept in Jira | explains | Jira Work Backend | `tcw.taxonomy/jira-work-backend`; `tcw.capabilities/web/see-jira-owned-work-read-only` | rename; move two facts out (below) |
| Suggestions as you type | both; mainly explains | Suggestions and Fixed Choices | `tcw.capabilities/web/pick-references-and-known-values-from-suggestions` | rename; move under Editing and creating objects |
| Security | explains | Security | none; a plain noun is enough | keep; lines 345-346 (missing assets, port taken) move to Running the server |
| Building the client (contributors) | instructs | Building the web app's client | none | move to CONTRIBUTING.md |

The text above Contents (lines 6-28) also needs a heading: **Running the
server**, instructional, no term.

**Facts that should move to another guide**

- **Building the client** (lines 348-366) goes to CONTRIBUTING.md.
  docs/development/documentation.md says a file about how TCW is built is for
  contributors (question 3). CONTRIBUTING.md already lists `pnpm build`,
  `test` and `lint` and the Node.js version. It lacks `pnpm check:build`, where
  the source and the built files are, and the rule to commit them together.
- **How many searches Jira gets** (lines 266-269) goes to jira.md, "Several
  projects in one Jira project", which owns the topic but does not mention the
  second search a ticked tag filter causes. Keep a link here.
- **A parent or blocker Jira cannot link** (lines 275-278) is already in
  jira.md, "Parents and blockers Jira cannot link". Keep one sentence and a link.

Nothing should move into this guide.

## 3. Proposed table of contents

- **Local Web App** (guide title)
- Running the server
- Views
    - Work Board
    - Work Item Pages
    - Taxonomy and Capability Trees
    - Theme
- Scope and Other Projects
    - Scope Control and Project Filter
    - Capability Status by Project
    - Read-Only Objects of Other Projects
    - Links Between Projects
- Unavailable Content
    - Unavailable Projects
    - Partial Pages
    - Missing Parents
- Editing and creating objects
    - Work Items
    - Taxonomy Entries and Capabilities
    - Suggestions and Fixed Choices
    - Save Checks (lines 240-249: a save over a newer version, warnings afterwards)
    - Transitions
- Jira Work Backend
- Security

Views comes first because a reader needs the tabs before the scope control that
changes them. No `####` is needed. Jira Work Backend stays flat: after the
moves it is about 15 lines. "Theme" is two lines, but a reader looks for it by
name; `tcw.capabilities/web/choose-a-theme` supplies it.

## 4. Entries to add, change or delete

**Add: none.** I considered and rejected:

- "Served project": it is what multi-repo.md:58 calls the active project. See
  Questions.
- "Scope control" and "project filter": labels of two controls, already in the
  descriptions of `scope` and `local-web-app`.
- "Board", "theme" and "revision": ordinary words here, and only "board" is
  used outside this app.

**Change:**

- `tcw.capabilities/web/pick-references-and-known-values-from-suggestions`:
  **its description is wrong.** It lists "parent, blocked-by and blocks
  fields", but neither work item form has a Blocks field
  (web/client/src/ui/work-forms.tsx has only Parent and Blocked by), and the
  guide says to set Blocked by on the other item (lines 219-220). Drop "and
  blocks".
- `tcw.capabilities/web/choose-a-theme`: rename it from "Choose the web
  interface theme" to "Choose a theme for the local web app".
- `tcw.capabilities/web/editing`,
  `tcw.capabilities/capabilities/configure-the-capabilities-store-location` and
  `tcw.capabilities/taxonomy/configure-the-taxonomy-store-location`: say "web
  app" instead of "viewer".
- Optional: `tcw.capabilities/web` has `tcw.taxonomy/cli` as its Subject, though
  it is about reading a project. `tcw.taxonomy/project` fits better.

**Delete: none.** I searched both ledgers for web, serve, browser, viewer, scope
and loopback, and the taxonomy for theme, revision and suggest. There is one
term for the app, and its five capabilities cover different things.

No disagreement with depend-on-tcw.md, the only other report present when I
wrote this. Of the agreed terms, only Inheritance applies here (line 81).

## 5. Body wording

1. Line 1: "local web viewer" -> "Local Web App".
2. Lines 50-53: "relatives". The `project` term calls ancestors and descendants
   the project's **family**.
3. Lines 50, 79, 209, 221, 295 and 304: "served project", where the other guides
   say **active project**.
4. Lines 61-66 explain what each scope covers, which cli.md owns. Keep the
   control's labels and the link.
5. Lines 98-104: "whose project", "its own project" -> **owning project**.
6. Lines 253-258: "moves an item from one stage to another" is a **transition**.
   Use the term once, beside the plain words.
7. Lines 270-271: "inbox tickets" is right, but should link to where jira.md
   explains adopting them.
8. Line 313: "the names already on items and you". "You" is the **user
   identity**; say where the name comes from, or link to it.
9. Lines 328-329: "the chosen object's address, `tcw://` followed by its full
   identifier" -> "the object's **`tcw://` address**".
10. Lines 122, 202 and 311 say "as above" or "described above". Moving sections
    makes these wrong; replace each with a link.

**Where the word "record" is used:**

- Easy to avoid: 26 ("a change to an object"), 240 ("the file or object
  changed"), 263 ("Jira keeps each item's request, comments, stage and
  properties").
- Hard to avoid: 92 and 167, which mean one object in `--json` output. cli.md
  has the same problem in its heading "Output records: `--json`", so whatever
  is chosen there should be used here.
- The heading at 165 (and its contents line, 39) disappears with the merge.
- 277, "is recorded in", is the verb and is not ambiguous.

## 6. Links that would break

No file links to a heading of this guide: a search of the repository, except
node_modules, .git and .venv, for `web-viewer.md#` found nothing. Only the
guide's own contents list breaks:

- web-viewer.md:32 -> The project served, and the others it can show
- web-viewer.md:33 -> The scope control and the project filter
- web-viewer.md:34 -> What the app shows of a capability across projects
- web-viewer.md:35 -> Another project's objects are read-only
- web-viewer.md:36 -> Following links between projects
- web-viewer.md:37 -> When another project cannot be read
- web-viewer.md:38 -> When part of the page cannot be read
- web-viewer.md:39 -> The records are the command line's
- web-viewer.md:40 -> What you can read
- web-viewer.md:41 -> What you can edit and create
- web-viewer.md:42 -> No lifecycle moves
- web-viewer.md:43 -> When the work is kept in Jira
- web-viewer.md:44 -> Suggestions as you type
- web-viewer.md:46 -> Building the client (contributors)

Other things to keep in mind:

- tests/serve/test_wording.py requires the guide to contain "never changes git
  state" and never "node" or "nodes" as a word. Keep that sentence in
  Transitions.
- tests/test_docs_describe_3_0.py:511 looks up the README heading "TCW Local Web
  App", which stays as it is.
- If the file itself were renamed, these would change: README.md:437 and 451,
  linking-and-validation.md:125, taxonomy-and-capabilities.md:769,
  tests/serve/test_wording.py:49 and tests/test_docs_describe_3_0.py:90.

## 7. Questions for the user

1. **Should the file be renamed to `local-web-app.md` too?** I recommend no. The
   name would match the term, but links from outside the repository to the
   guide would break.
2. **May the "Building the client" section leave the user guides for
   CONTRIBUTING.md?** I recommend yes; it is of no use to someone running TCW.
3. **"Active project" or "served project"?** I recommend "active project (the
   one `tcw serve` was started in)" at first mention, then "active project". The
   multi-repo.md audit should decide whether "active project" becomes a
   registered term; it is not one today.
