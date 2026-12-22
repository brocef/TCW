# The ten guide audits, combined

One read-only audit was made of each guide on 2026-12-22. Each report beside
this file has a row for every heading, a proposed outline, entries to change
and the links that would break. This file settles the points where they overlap.
The user answered its open questions the same day; see "Decided by the user".

## Top-level sections, today and proposed

| Guide | Today | Proposed |
| --- | --- | --- |
| configuration | 11 | 7 |
| taxonomy-and-capabilities | 10 | 7 |
| work | 10 | 6 |
| cli | 13 | 5 |
| multi-repo | 11 | 8 |
| jira | 15 | 7 |
| linking-and-validation | 3 | 4 |
| web-viewer | 7 | 7 |
| ai-harness | 5 | 5 |
| depend-on-tcw | 6 | 6 |

## Settled between the reports

- **Lifecycle Stages** is the title in the work guide, which owns what stages
  are. The configuration guide's section is "Turning stages on and off".
- **Lifecycle Hooks** is the title in the configuration guide. The work guide
  uses "After a Transition".
- **Bindings** is its own section in the configuration guide, since hooks and
  prompts both use them.
- **Missing** means not on this machine; **unavailable** means it cannot be
  read, for whatever reason. "Missing Parents", "Missing Projects" and
  "Unavailable Projects" are therefore all kept.
- **Object** gets one definition: a taxonomy entry, a capability or a work
  item, which TCW keeps in a store and names with a full identifier.
- **The word "record":** "object" for all three kinds, and no second word for
  terms and capabilities as a pair. "Row" is for JSON output.
- **Other projects' items** (jira, work) and "A parent not on this machine"
  (taxonomy-and-capabilities) go to multi-repo, although its own report, written
  first, expected nothing to move in.
- **Into cli:** "How records mark overrides", "Names of people" and "Git State", as a `###` under "Commands".
- **How each harness delivers composed text** is explained in the AI harness
  guide; the configuration guide keeps one sentence and a link.

## Decided by the user

1. One word, "object", for a taxonomy entry, a capability and a work item.
   There is no different word for the first two.
2. The new terms below are approved, with Object as the only word of its kind.
3. Text may move between guides, and repeats may become links.
4. The Jira guide's part for people outside engineering may keep everyday
   titles, but as few as possible. TCW is not inherently an engineering tool:
   anyone familiar with a product should be able to read its taxonomy and
   capabilities. Only work items are highly technical, at least in theory.
5. `project-registry` becomes "Related Projects".
6. "The records gate" becomes "the ledger gate", in the tool's messages too.
7. The 19 terms named after skills are deleted, as a work item of its own.

## New terms

Dynamic Prompting, Procedure, Binding, Inheritance, Documentation Entry,
Object, Ledger, Output Contract, Finding, Validation, Project Family, Active
Project, Project Lookup, Missing Project, Stage Mapping, Adoption, Gate,
Verdict, Work Backend, AI Harness.

TCW Plugin is added only if the 19 terms named after skills are deleted.

## Entries and text found wrong

Checked against the repository when the reports were combined:

- `work-item/handoff` says a handoff is deleted after it is read; the skills
  say handoffs are never deleted.
- `manifest` names the 3.x `projects:` key.
- `cli` leaves out `tcw migrate` and `tcw project convert-records`.
- `capability/subject` says "single" term; a capability may name several.
- `web/pick-references-and-known-values-from-suggestions` lists a "blocks"
  field that neither form has.
- The configuration guide says a script over the output limit "contributes
  nothing"; the whole prompt fails.
- `parent-link` is misleading about creating work in a child project.
- `load-order` and `cli/read-ancestors-in-one-load-order` leave out that
  `tcw project info` prints the warning too.
- `override` leaves out that labels combine key by key.
- `work-item/comment` and `work/comment-on-a-work-item` say only a forced move
  or a discard saves its reason; any move given a reason does.
- The work guide says one command changes a stage, then names two.
- The linking guide says the namespace is the store an object is in; it is the
  kind of object, which tells you the store.
- Anything else a report calls wrong in its sections 4 and 5.
