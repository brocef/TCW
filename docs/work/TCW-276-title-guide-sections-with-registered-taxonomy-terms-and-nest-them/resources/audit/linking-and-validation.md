# Audit: docs/guide/linking-and-validation.md

## 1. Verdict

The first half (identifiers and addresses) is close to the pattern: its titles
already come from registered terms and mostly need only Title Case and tidier
nouns. The validation half is far from it. Its titles are sentences ("What it
prints", "What it checks"), its main noun, *finding*, is not registered, and
it describes each check twice: once in a 110-line list and again in a table of
about 45 rows.

## 2. Every section

All identifiers below are in `tcw.taxonomy/` or `tcw.capabilities/`.

| Current title | Explains, instructs or both | Proposed title | Term or capability | Action |
| --- | --- | --- | --- | --- |
| Full identifiers | explains | Full Identifiers | `tcw.taxonomy/full-identifier` | rename (case only) |
| `tcw://` addresses | explains | `tcw://` Addresses | `tcw.taxonomy/tcw-address` | rename (case only); its linking sections move to "References" |
| An object's address | explains | Object Addresses | `tcw.taxonomy/tcw-address`, with NEW `object` | rename |
| A folder's address | explains | Folder Addresses | `tcw.taxonomy/tcw-address`, whose description says "folder address" | rename |
| The rules both kinds share | explains | Address Syntax | none; a plain noun title is enough | rename |
| Linking one object to another | both, mainly instructs | Linking one object to another | `tcw.capabilities/cli/reference-a-tcw-object`; `tcw.taxonomy/reference` for the parent section | keep the title; move under a new parent, "References" |
| Links written for TCW 3.x | explains | TCW 3.x Links | none | rename; move under "References"; shorten to one or two sentences and a link (see below) |
| `tcw validate`: one check of the whole project | both | Validation, with the commands in a child section, "Running `tcw validate`" | NEW `validation`; `tcw.capabilities/cli/validate-a-project` | rename and split |
| What it prints | explains three things: findings, the line for each check, exit codes | Findings; Check Results | NEW `finding`; "Check Results" has no term | split; the exit codes go to "Running `tcw validate`" |
| A link that is known to lead nowhere | instructs | Marking a link as known to be missing | `tcw.capabilities/cli/mark-a-link-as-known-to-be-missing` | rename; move under "References" |
| When a problem stops the run | explains | (none) | none | merge into "Check Results", which already explains `skip` |
| What it checks | explains | Checks | none of its own; defined inside NEW `validation` | rename; split into one `####` for each check |
| The findings of a TCW 4 project | explains (reference table) | (none) | NEW `finding` | merge: put each group of rows under the check that reports it |
| A record of the wrong shape | explains | (none) | `tcw.taxonomy/state-file` | merge into "Checks", under "Files" |
| A leftover inheritance file from before 2.5.0 | both | (none) | none | merge: one table row under "Stores", linking to the 2.4-to-2.5 migration guide |

Reasons for the larger changes:

- **Splitting "Checks" by the printed name.** `tcw validate` ends with a line
  for each check: `configuration`, `projects`, `stores`, `files`, `links`,
  `taxonomy`, `capabilities`, `work` and `jira` (`tcw/findings.py:17`). A
  reader who sees `stores: fail` today finds no section called "Stores". Using
  the printed names as headings answers that, and putting the message rows
  beside the description ends the double lookup. An earlier item, TCW-41,
  deliberately left "What it checks" whole because "it is one list"; that was
  before the per-check lines existed (TCW-14), so the decision deserves a fresh
  look.
- **One shared group for object folders.** A misplaced file or folder is
  reported under `taxonomy`, `capabilities` or `work`, whichever store it is
  in, with the same messages. Repeating the rows three times would be worse
  than one section, "Object Folders", that says so.
- **"Marking a link..." moves out of validation** because it is something a
  writer does to a link. "Links" under "Checks" keeps one sentence and a link.
- **TCW 3.x links.** `docs/upgrading/migration-guide-3.X-to-4.0.0.md:819-825`
  already has the old and new forms and the upper-case rule. This guide needs
  only what `tcw validate` reports and a link.
- **The pre-2.5.0 file.** `docs/upgrading/migration-guide-2.4.X-to-2.5.0.md`,
  "How you find out", covers why it exists and that the report stays. It quotes
  the message of that time, so the current message must stay here, in the row.

No section should move to or from another guide. Exit codes are owned by
`cli.md` (rule R2), which already states the ones for `tcw validate`, including
`--allow dangling-links`; this guide can shrink to a sentence and a link.

## 3. Proposed table of contents

- Full Identifiers
- `tcw://` Addresses
    - Object Addresses
    - Folder Addresses
    - Address Syntax
- References
    - Linking one object to another
    - Marking a link as known to be missing
    - TCW 3.x Links
- Validation
    - Running `tcw validate`
    - Findings
    - Check Results
    - Checks
        - Configuration
        - Projects
        - Stores
        - Files
        - Links
        - Object Folders
        - Taxonomy and Capabilities
        - Work Items

"Projects" takes the manifest entries as well as parent and child links: both
are reported by the `projects` check (`tcw/cli.py:328-348`). I confirmed the grouping from the source, not by provoking every
message, so whoever moves the rows should check each row's group against a run.
`jira` needs only a sentence under "Work Items" linking to the Jira guide's
"Checking the workflow", which owns it.

The guide's own title can stay "Linking and Validation" (Title Case), and the
file name should not change.

## 4. Entries to add, change or delete

**Add `finding` (Vocabulary).** "One problem a TCW check reports, on one line:
its severity (`error`, `warning` or `unresolved`), where it is, and what is
wrong. Unresolved means the check could not be made, because what it needs is
not on this machine."
Why: it has a fixed shape and its own class (`tcw/findings.py:22`), and the
word is used in five guides, the README, two taxonomy descriptions and eleven
capabilities. `tcw taxonomy search finding` returns only `organising-folder`,
whose text uses the word undefined. Two uses fall outside the definition:
`tcw capabilities drift` prints `<kind>: <path>: <message>` and also calls
those findings (`cli.md:145`), and the work skill uses "findings" for what a
person saw at qa. The first could be described as a finding with a kind instead
of a severity; the second is ordinary English and can stay.

**Add `validation` (Feature).** "Checking a whole project with `tcw validate`:
its configuration, related projects, stores, files, links, taxonomy,
capabilities and work items. Each of these is a named check that passes, fails
or is skipped, and reports findings." Vocabulary: `finding`, `project`,
`reference`, `store`.
Why: `cli/validate-a-project` and `cli/mark-a-link-as-known-to-be-missing` name
`project-registry` as their Feature, whose description is about finding related
projects and never mentions validation. Both should name `validation` instead.
`taxonomy/validate-the-taxonomy`, `capabilities/validate-capabilities` and
`work/check-a-jira-project-against-the-stage-mapping` name three further
Features; moving those is optional, since each also fits where it is.

**Add `object` (Vocabulary).** "A taxonomy entry, a capability or a work item:
anything TCW keeps in a store and names with a full identifier."
Why: this guide defines it in its first sentence (line 27) and uses it
throughout. The ledger already depends on it: `object-folder`,
`owning-project`, `namespace`, `state-file` and `override` all say "object",
and no entry defines it. It is also the ready replacement for "record" (section
5). It is not a generic noun here, because it means exactly three things.

**Change `reference`.** Widen it to: "A pointer from one object to another,
which names its target by full identifier: either stored in a field, such as a
capability's `Subject` or a work item's blockers, or written in the object's
Markdown text as a `tcw://` link." Keep its sentences on ownership and moving.
Why: the present text covers only the stored kind, yet
`cli/reference-a-tcw-object`, `cli/mark-a-link-as-known-to-be-missing` and the
README use the word for `tcw://` links. This also avoids a separate `link` term,
which would collide with `parent-link`.

**Change `full-identifier`.** Add that the last part, the path of folder names,
is called the **id-path**. The guides and several terms use "id-path", and no
entry says what it is. It does not need its own entry.

**No term for a known-missing link.** It is one comment with one effect, fully
described by its capability, which also supplies the title.

**No separate terms for "check", "severity" or "unresolved".** Each is defined
in one clause of `validation` or `finding`.

**Keep `namespace` and `tcw-address`; delete nothing.** I searched
`docs/taxonomy` and `docs/capabilities` for the full identifiers of
`reference`, `tcw-address`, `full-identifier`, `namespace`, `state-file`,
`object-folder` and `organising-folder`; every one is linked from other entries.
I did not check the other terms.

## 5. Body wording

Most important first:

1. **37-38**: says the namespace "is the store the object is in". The term says
   it is the kind of object, which tells you which store holds it. Say that.
2. **126**: "structured references (a capability's `Subject`...)" should be
   "references stored in fields", matching the widened term.
3. **395, 396**: "a folder that only groups objects" and "A folder that groups
   objects" are `tcw.taxonomy/organising-folder`. Use "organising folder".
4. **301-304, 392-394, 397**: "each object's folder", "an object's folder" is
   `tcw.taxonomy/object-folder`.
5. **448**: "A YAML file TCW writes as a record, an object's state file" can be
   just "An object's state file".
6. **448-455** defines "state file" a second time after 302. Define it once.
7. **131-132, 310**: "the record layouts" and "Record layouts" use the
   registered term `record-layout`. The report on `taxonomy-and-capabilities.md`
   renames it "Metadata Layout"; if that is accepted, change both and name the
   `record-layout` key beside the first.
8. **220-222**: "the record of a term or a capability" means the file that
   holds its fields.
9. **143**: "`<axis>`" is the 3.x word for what is now the namespace. Correct
   as a quotation of the old form, but it should say so.

**The word "record".** The guide uses it for two different things: the file
(221, 448) and the object (131, 297, 300, 329, 340, 351, 365, 457). "Object" fits
the second everywhere, and "state file", "fields" or "`description.md`" the
first. It is hard to avoid in:

- the `record-layout` key, `tcw project convert-records` and the messages at
  400, 401 and 403, which quote real names and output;
- the term "record layout" (310), named after that key;
- "the records gate" (377), a name taken from the work guide;
- "a record folder for a stage Jira keeps" (347-348), another meaning: a
  stage's folder of rounds;
- "progress record" (436-437), the migration's own file. This is an ordinary
  use and could become "progress file", except where a message is quoted.

## 6. Links that would break

From other files, one (searched the whole repository except node_modules, .git
and .venv for `linking-and-validation.md#`):

- docs/guide/taxonomy-and-capabilities.md:489 -> `#the-findings-of-a-tcw-4-project`.
  It is about record layouts, so it should point to `#taxonomy-and-capabilities`
  under "Checks".

Inside the guide:

- 9-23, the contents list, every changed entry
- 172 -> `#what-it-checks`
- 326 -> `#a-link-that-is-known-to-lead-nowhere`

"Full Identifiers", "`tcw://` Addresses" and "Linking one object to another"
keep their anchors, because anchors ignore letter case.

Mentions of headings by name in finished work items under `docs/work/` are
history and need no change. Links to the guide as a whole keep working.

In the other direction, line 132 links to
`taxonomy-and-capabilities.md#where-a-records-fields-are-kept`, a title the
user has already called bad. The report on that guide renames it "Metadata
Layout", so line 132 must follow. Lines 239
(`cli.md#exit-codes`), 174 (`jira.md#checking-the-workflow`), 129
(`taxonomy-and-capabilities.md#renaming-and-moving`), 379
(`work.md#built-in-gates`) and 58 (`cli.md#naming-an-object`) depend on the
other audits.

## 7. Questions for the user

1. **Should "object" be registered, and become the general word for a taxonomy
   entry, capability or work item?** Recommendation: yes. It is already what the
   ledger and this guide say, and it settles most uses of "record" here. It does
   not settle the names `record-layout` and `convert-records`.
2. **May the findings table be divided among the checks?** Recommendation: yes.
   The cost is losing one table that a reader can scan or search from top to
   bottom; searching the page for a message still works.

A side observation, outside this item: some messages in the table are also
quoted in `multi-repo.md`, and in `skills/configure/references/stores.md:44` and
`projects.md:113`, which own the exact messages of configuration keys (R3k).
Dividing the table would be a good moment to replace those copies with links.

**Other reports.** I read those on `depend-on-tcw.md`, `configuration.md` and
`taxonomy-and-capabilities.md`; no others were in the folder yet. I disagree
with none of them. Three points meet this guide:

- *Metadata Layout* (the renamed `record-layout`): used above.
- *Ledger* (a question in the taxonomy report) fits beside `object`: a ledger is
  the set, an object is one member of it. This guide says "ledger" at 370-375
  and 473. Work items are objects but belong to no ledger, so "ledger" cannot
  replace `object`.
- *Inheritance* should be used under "Taxonomy and Capabilities".

Dynamic Prompting, Procedure and Binding do not arise in this guide.
