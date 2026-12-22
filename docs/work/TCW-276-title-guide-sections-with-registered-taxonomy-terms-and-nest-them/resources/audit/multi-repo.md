# Audit: docs/guide/multi-repo.md ("Related projects")

## 1. Verdict

The guide is a medium distance from the pattern. Most of its subjects already
have a registered term, but only "Manifests" uses its term as the title, and 11
sections sit flat at the top level. Most of the work is renaming and grouping.
Four entries need correcting because they say things that are not true of TCW 4,
or cover less than the guide needs.

## 2. Every section

Identifiers are in `tcw.taxonomy/` unless written in full.

| Current title | Explains, instructs or both | Proposed title | Term or capability | Action |
| --- | --- | --- | --- | --- |
| A project and the active project | explains | Projects and the Active Project | `project`; NEW `project/active-project` | rename |
| Parents and children | explains (heading only, no text of its own) | Project Family | NEW `project-family` | rename; also takes in Load Order |
| Parent links: `parents:` | explains | Parent Links | `parent-link`: fits exactly | rename |
| Children: `children:` | both, mainly explains | Child Projects | none of its own; covered by `parent-link` and `tcw.capabilities/cli/list-a-projects-children` | rename |
| The load order | explains | Load Order | `load-order`: fits exactly | rename; move to `###` under Project Family |
| Where a related project is on this machine | explains | Project Locations | none; plain noun title. Nearest: `tcw.capabilities/cli/find-where-a-project-is-on-this-machine` | rename |
| Manifests | explains | Manifests | `manifest`: name fits, description is out of date (part 4) | keep |
| How TCW looks for a project | explains | Project Lookup | NEW `project-lookup` | rename |
| A related project not on this machine | explains | Missing Projects | NEW `project/missing-project` | rename; move to `###` under Project Locations |
| Views of the whole family: `--scope` | explains | Scope | `scope`: fits exactly | rename; move to `###` under a new parent, "Working across projects"; move its second paragraph to another guide (below) |
| Changing another project's objects | both, mainly instructs | Changing another project's objects | explanation comes from `owning-project` | keep the title; move to `###` under "Working across projects" |
| Stores in another repository | both, mainly explains | Store Locations | `configurable-component-store-location`: fits | rename; split into a lead and two `###` sections |
| Fetching what is missing: `tcw project provision` | explains | Provisioning | `provisioned-component-stores`, renamed and widened to `provisioning` | rename |
| Fetching at another branch, for one run | instructs | Fetching at another branch, for one run | part of `tcw.capabilities/cli/fetch-a-project-that-is-not-on-this-machine` | keep |
| Where a clone may be placed | explains | Clone Placement | none; plain noun title. Same capability as the row above | rename |
| Folders that stopped clones leave behind | both, mainly explains | Interrupted Clones | none; plain noun title | rename |
| Git worktrees | explains | Git Worktrees | none, because the word is git's; `tcw.capabilities/cli/run-from-a-git-worktree` | keep (capital letter only); divide into three `###` sections |
| Moving from 3.x | explains | Migration from 3.x | `migration`: fits | rename |

**How the splits work**

- **Store Locations.** Lines 489-522, the two forms a location can take, stay as
  the lead. Lines 524-551, which say stores never nest, share a folder or loop,
  become "Store Separation". Lines 553-580, the `repository` block and keeping
  the store up to date, become "Home Repository" (`store/home-repository`).
- **Git Worktrees.** One bullet, lines 768-804, runs for 37 lines. I suggest
  "Tracked and Personal Files" (751-760), "Paths Outside the Repository"
  (761-767) and "Worktrees Inside Another Checkout" (768-804).
- **Changing another project's objects.** Only its first few sentences state the
  ownership rule, and the instructions need them, so I would not split it.

**Text that should move to or from another guide**

- **Lines 428-433 move to the taxonomy guide's "Labels" section.** They explain
  `labels-by-project`. That guide's lines 247-252 already say nearly all of it,
  then send the reader back here for "more". Move the one extra sentence and
  delete the pointer at taxonomy-and-capabilities.md:252.
- **Lines 392-406 shrink to one sentence and a link.** The command line guide's
  "A covered project that cannot be read" (cli.md:269) states the same outcomes
  and wording in full, and that guide owns rules every command shares (R2).
- **Nothing needs to move in.** The configuration guide ("When a parent is not
  on this machine"), the taxonomy guide ("A parent not on this machine") and the
  web guide ("When another project cannot be read") each cover their own side of
  a missing project. They should use the same term and link to "Missing
  Projects".

## 3. Proposed table of contents

- Projects and the Active Project
- Project Family
    - Parent Links
    - Child Projects
    - Load Order
- Project Locations
    - Manifests
    - Project Lookup
    - Missing Projects
- Working across projects
    - Scope
    - Changing another project's objects
- Store Locations
    - Store Separation
    - Home Repository
- Provisioning
    - Fetching at another branch, for one run
    - Clone Placement
    - Interrupted Clones
- Git Worktrees
    - Tracked and Personal Files
    - Paths Outside the Repository
    - Worktrees Inside Another Checkout
- Migration from 3.x

"Working across projects" is an instructional title, so it is in sentence case.
The guide has no need for `####`.

## 4. Entries to add, change or delete

### Add

- **`project-family`, "Project family".** A project's ancestors and descendants
  together, never its siblings: the projects `--scope` can cover and
  `tcw project provision` fetches. *Why:* the guide uses "family" throughout,
  and today the only definition is one sentence inside the long `project` entry.
- **`project/active-project`, "Active project".** The project a command runs as:
  the nearest folder holding `.tcw/tcw-config.yaml`, going up from the current
  folder or the one given to `tcw -C`. *Why:* three guides use the name on 21
  lines, while the `project` entry calls the same thing the "current project".
- **`project-lookup`, "Project lookup".** How TCW finds a project's folder on
  this machine from its ID: `TCW_PROJECT_<ID>`, then a manifest entry, then a
  search of nearby folders. *Why:* the guide and several capabilities already
  say "the lookup" without defining it.
- **`project/missing-project`, "Missing project".** A related project that is
  named but whose folder is not on this machine. Commands that need what it
  passes down stop; the others carry on. *Why:* five guides have a section on
  this, each with different wording. This is the least necessary of the four.

### Change

- **`manifest`: correct a false statement.** It says listing a project does not
  connect it, "which only `projects:` in `.tcw/tcw-config.yaml` does". That is
  the 3.x key. In 4.0 it is `parents:` and `children:` (guide, lines 248-250 and
  808-812).
- **`parent-link`: correct a false statement.** It says listing a child "lets
  work be created in the child from the parent and the other way round". A
  command creates objects only in the project it runs as
  (`tcw.capabilities/cli/change-objects-only-in-the-project-that-owns-them`).
  Listing a child is what lets the parent's commands reach it, as with
  `--scope down`.
- **`load-order`: complete the list of places that warn.** `tcw project info`
  prints the warning too (tcw/project_cli.py:294).
  `tcw.capabilities/cli/read-ancestors-in-one-load-order` says "no other command
  prints it", which is wrong for the same reason.
- **`provisioned-component-stores`: rename to `provisioning`, and widen.**
  "Fetching, with `tcw project provision`, the stores and the projects of the
  family that a project declares but does not have on this machine." *Why:* it
  covers stores only, but the command and the guide section also cover projects.
  Six capabilities and `setup-skill` name it. Then set the Feature of
  `fetch-a-project-that-is-not-on-this-machine`, now `project-registry`, to it.
- **`store/home-repository`: widen to projects.** It says only "the repository a
  component store lives in", but
  `tcw.capabilities/cli/declare-a-connected-projects-home-repository` already
  uses it for a project's repository. If widened, it no longer belongs under
  `store`.
- **`project-registry`: rename to `related-projects`** (question 1). Its
  description matches this whole guide, so I did not use it for any one section.
  No guide uses "registry" for this (only for tags), and there is no list where
  projects are registered.
- **`tcw.capabilities/cli/provision-declared-stores`: correct the name.** It is
  called "Provision the declared work store" but covers all three stores.
- **`tcw.capabilities/cli/choose-which-projects-a-list-or-show-command-covers`:
  add the Subject `scope`.** It has no Subject, and no capability names `scope`.
- **`tcw.capabilities/cli/point-tcw-at-a-project-i-already-have`: change the
  Feature** from `provisioned-component-stores` to `project-registry`. It is
  about finding a project, and fetches nothing.

### Delete

None. `scope` looks unused in the capabilities (I searched docs/capabilities and
docs/taxonomy for `taxonomy/scope`, and only `local-web-app` names it), but the
cause is the missing Subject above.

### Other reports

Only depend-on-tcw.md was in the folder when I wrote this. Nothing in it
conflicts with this one. Of the terms already agreed, only Inheritance touches
this guide: "Parent Links" says what `inherit` passes down, and should use the
word and link to the taxonomy guide's section.

## 5. Body wording

1. **Lines 678-720, "owner" and "owning project" (wrong use).** Here they mean
   the project whose `.tcw/` holds a manifest. `owning-project` means the project
   whose store holds an object. Line 715, "run the command as the owning
   project", is the most misleading. Say "the manifest's project".
2. **Lines 12 and 508, "`.path` address".** The registered name is "folder
   address" (`tcw-address`), which line 456 already uses.
3. **Lines 437-439.** They describe the owning project without naming it until
   line 452. Introduce the term in the first sentence.
4. **Lines 553-558, "a `repository` block".** Say that it declares the store's
   home repository.
5. **Lines 90-91, 132 and 205, "family".** Used before it is defined. Define it
   in the lead of "Project Family", which has no text now.
6. **Line 392, "a family view".** Say "a command run with a wider scope".
7. **Lines 302, 318-319 and 297, "the lookup".** Define it at line 260.
8. **Lines 334-341 and 393.** "Not on this machine", "not be here" and "not
   here" mean what lines 361, 383 and 388 call the "missing project". Define that
   name in the section's first sentence, then use it.
9. **Line 808, "connected".** The guide says "related" everywhere else, but the
   two ledgers mostly say "connected project". Choose one; I suggest "related".

**Where "record" is hard to avoid.** The guide uses the noun twice:

- line 482, "written in the naming item's own record": "in the naming item's own
  files" works;
- line 534, "so a record is never written into another project's folder": "an
  object" works, and is this guide's usual word.

So neither is truly hard to avoid here.

## 6. Links that would break

**Inside the guide**

- Contents: lines 29-34, 36-38, 40, 41, 43, 44 and 46. Lines 35, 39, 42 and 45
  keep their anchors, though 39 also changes level. The new sections need lines.
- Line 409 -> "How TCW looks for a project".
- Line 597 -> "Fetching at another branch, for one run" keeps working.

**From other files**

- docs/development/documentation.md:207 -> "Parents and children"
- docs/development/documentation.md:217 -> "How TCW looks for a project"
- docs/development/documentation.md:218 -> "Where a clone may be placed"
- docs/development/documentation.md:219 -> "Moving from 3.x"
- docs/development/documentation.md:220 -> "Stores in another repository"
- docs/upgrading/migration-guide-3.X-to-4.0.0.md:348 -> "The load order"
- docs/upgrading/migration-guide-3.X-to-4.0.0.md:962 -> "Where a clone may be placed"
- docs/changelogs/v4.4.0.md:496 -> "Where a clone may be placed"
- skills/configure/SKILL.md:58 -> "Where a clone may be placed"
- skills/configure/references/projects.md:206 -> "Where a clone may be placed"
- skills/setup/references/project.md:140 -> "Where a clone may be placed"
- skills/work/SKILL.md:171 -> "Where a clone may be placed"
- skills/work/references/commands.md:29 -> "Where a clone may be placed"

The changelog line has to change although it is history, because
tests/test_documentation_layout.py checks every Markdown link outside
docs/work/. Finished items under docs/work/ also link to "Where a clone may be
placed"; that test skips them, so they can stay as they are.

**Mentions in words, which no link check catches**

- Line 61 names "Changing another project's objects", which stays.
- Line 425 names the command line guide's "Which projects a command covers". It
  must change if that guide's audit renames the section.
- Several link texts in the files above quote the old title and should change
  with the link.
- docs/release-notes/v4.4.0.md:155 quotes "Where a clone may be placed". It is
  history and not a link, so leave it.

## 7. Questions for the user

1. **Should `project-registry` be renamed "Related Projects"?** I recommend yes.
   Its description is this guide's subject, and the guide would then take its own
   title from a term. The cost is changing the 25 capabilities that name it.
2. **Should fetching stores and fetching projects be one Feature,
   "Provisioning"?** I recommend yes, because one command does both. The other
   choice is a second Feature for projects, which would leave this section's
   title with two sources.
3. **Is "Missing project" worth a term?** I recommend yes, because five guides
   describe it differently. If not, "Missing Projects" still works as a plain
   title.
