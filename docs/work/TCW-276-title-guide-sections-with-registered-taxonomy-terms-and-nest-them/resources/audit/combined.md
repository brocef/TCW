# The ten guide audits, combined

One read-only audit was made of each guide on 2026-12-22. Each report beside
this file has a row for every heading, a proposed outline, entries to change
and the links that would break. This file settles the points where they overlap.
It is a proposal: the user has not yet approved it.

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
- **The word "record":** "object" for all three kinds, "entry" or the exact
  kind for terms and capabilities, "row" for JSON output.
- **Other projects' items** (jira, work) and "A parent not on this machine"
  (taxonomy-and-capabilities) go to multi-repo, although its own report, written
  first, expected nothing to move in.
- **Into cli:** "How records mark overrides", "Names of people" and Git State.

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
