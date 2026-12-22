# Audit: docs/guide/taxonomy-and-capabilities.md

I read the reports on `configuration.md` and `depend-on-tcw.md`; no others were
in the folder yet. I disagree with neither. The definition of Inheritance below
meets the configuration report's condition that it cover shared configuration,
and this guide should use Procedure where it describes the writing
instructions (lines 906-910).

## 1. Verdict

The guide is far from the pattern: only "Labels" is a registered term
as written, eight sections about inheritance sit in one flat list, and three
closely related sections (marks, mixed status, drift) stand outside the groups
they belong to. Most of the how-to titles are good and can stay. Three passages
repeat facts that another document owns, so this is partly a job of moving and
cutting text, not only of renaming.

## 2. Every section

27 headings, in the guide's order. "Line" is the heading's line today.

| Line | Current title | Explains, instructs or both | Proposed title | Term or capability | Action |
| --- | --- | --- | --- | --- | --- |
| 53 | `tcw taxonomy`: the nouns | both: the two kinds of entry, then a long sample | **Taxonomy**, with a new child **Vocabulary and Features** holding lines 55-59 | `tcw.taxonomy/vocabulary`, `tcw.taxonomy/feature` for the child; the parent is the axis's own name (`taxonomy` in `tcw.taxonomy/namespace`) | rename, split |
| 141 | Adding a term | instructs | Adding a term | none needed (matches `tcw.capabilities/taxonomy/add-a-term`) | keep |
| 162 | Linking a feature to its vocabulary | instructs | Linking a feature to its vocabulary | none needed | keep |
| 174 | Labels | both | **Labels**, with children "Setting labels" and "Filtering by label" | `tcw.taxonomy/label` | keep the title, split below it |
| 254 | Bootstrapping a taxonomy or a capabilities ledger | instructs | same | none | move to the top; today it separates the two axes |
| 265 | `tcw capabilities`: the user stories | both: what a capability holds, then a long sample | **Capabilities**, with a new child **Capability Metadata** holding lines 267-290 | `tcw.taxonomy/capability` | rename, split |
| 357 | Adding and changing a capability | instructs | same | none needed | keep; move the meaning of `Missing` (line 363) up beside the list of statuses |
| 385 | Removing a capability | instructs | same | none needed (matches `tcw.capabilities/capabilities/remove-a-capability`) | keep |
| 395 | Checked references | explains | **References** | `tcw.taxonomy/reference` | rename |
| 408 | Where a record's fields are kept | both: the two layouts, then converting | **Metadata Layout**, with children "State File and Front Matter" and "Converting to the other layout" | `tcw.taxonomy/record-layout`, renamed (section 4) | rename, split |
| 492 | Renaming and moving | instructs | same | none needed | keep; move up, beside the two axes it covers |
| 528 | Inheriting and overriding | explains (parent) | **Inheritance and Overrides** | NEW `inheritance`; `tcw.taxonomy/override` | rename |
| 530 | What is inherited | explains | **Inheritance** | NEW `inheritance` | rename |
| 546 | Writing an override | instructs | same | `tcw.taxonomy/override` | keep; place under a new parent "Overrides" |
| 594 | How the two combine | explains | **Combined Fields** | none; plain noun title. The rule is in the description of `tcw.taxonomy/override` | rename, place under "Overrides" |
| 607 | Leaving a status to the projects that inherit it | both, mainly explains one status | **Delegated Status** | `tcw.taxonomy/capability/status` | rename, place under "Status Across Projects" |
| 637 | Undoing an override | instructs | same | none needed (matches `tcw.capabilities/capabilities/reset-an-override`) | keep, place under "Overrides" |
| 677 | An override whose original moved | explains | **Incomplete Overrides** | `tcw.taxonomy/override`; "incomplete" is the word `tcw validate` prints | rename, place under "Overrides" |
| 713 | Two unrelated parents at one path | explains | **Paths Shared by Unrelated Parents** | none; plain noun title, close to what `tcw project info` prints ("same path in two unrelated projects") | rename; link to "Load Order" in multi-repo.md |
| 746 | A parent not on this machine | explains | none | none | merge into multi-repo.md, "A related project not on this machine" |
| 757 | How records mark overrides | explains | none | none | merge into cli.md, "The keys of a record" |
| 773 | Mixed status across a family | explains | **Status by Project** | `tcw.capabilities/capabilities/see-each-projects-status-for-a-capability`; `show` prints "status by project:" and the web app has a section of that name | rename, place under "Status Across Projects" |
| 845 | Reading each project's status | both | none | same capability | merge into "Status by Project": it is an only child and repeats most of its parent |
| 878 | From a request to the records | explains, with some instruction | **Declared Changes** | none; plain noun title. "Declared" is the word `capabilities.yaml`, the gate and drift use | rename |
| 929 | Without a work item | instructs | **Checking the ledgers without a work item** | none; the section is about `tcw.taxonomy/extras-sync-records-skill` | rename |
| 944 | A project with no ledger of its own | both, mainly instructs | **Declaring a change in another project's ledger** | `tcw.capabilities/work/declare-capability-changes-in-a-child-projects-ledger` | rename |
| 973 | Drift | explains | **Capability Drift** | `tcw.capabilities/capabilities/detect-capability-drift` | rename, move into the last group |

## 3. Proposed table of contents

```text
## Bootstrapping a taxonomy or a capabilities ledger
## Taxonomy
    ### Vocabulary and Features
    ### Adding a term
    ### Linking a feature to its vocabulary
    ### Labels
        #### Setting labels
        #### Filtering by label
## Capabilities
    ### Capability Metadata
    ### Adding and changing a capability
    ### Removing a capability
    ### References
## Renaming and moving
## Metadata Layout
    ### State File and Front Matter
    ### Converting to the other layout
## Inheritance and Overrides
    ### Inheritance
    ### Overrides
        #### Writing an override
        #### Combined Fields
        #### Undoing an override
        #### Incomplete Overrides
    ### Paths Shared by Unrelated Parents
    ### Status Across Projects
        #### Delegated Status
        #### Status by Project
## Keeping the ledgers in step with the code
    ### Declared Changes
    ### Declaring a change in another project's ledger
    ### Checking the ledgers without a work item
    ### Capability Drift
```

## 4. Entries to add, change or delete

### Rename `record-layout` to Metadata Layout (`metadata-layout`)

"Metadata Layout" fits the section; "Metadata Storage Strategies" does not.

- The section describes one setting with two values, each saying which file
  holds the fields and how that file is arranged. That is a layout.
- "Layout" is already the word in the configuration key, in the error messages
  ("this record is in the <x> layout") and in the options of
  `tcw project convert-records`. "Strategy" appears in none of them.
- "Storage" would mislead. `tcw.taxonomy/store` is the registered term for
  where a whole axis is kept, and stores have their own location settings. A
  reader would expect `taxonomy.path` and `taxonomy.repository` here.
- "Metadata" is already the command line's word: `tcw capabilities add --help`
  says `--field` sets "one metadata field". The guide must define it, because
  line 268 says "its name and metadata", which leaves the name out, while the
  layout covers the name too.

Proposed description, first sentence: "How a project keeps the metadata of its
terms and capabilities (name, kind, status, links and every other field except
the description), chosen by the `record-layout` key of its own
`.tcw/tcw-config.yaml`." The two values then follow as today.

**What renaming the term but not the key means for readers:**

- They meet two names for one thing: "Metadata Layout" in the guide and the
  ledger, `record-layout` in their configuration file, in
  `tcw validate` messages and in `skills/configure/references/stores.md`. The
  shared word "layout" makes the link easy to see, but the section's first
  sentence and the term's description must both name the key.
- Someone who searches the guides for `record-layout` after an error must
  still land here, so the key has to stay in the section's text.
- The command `tcw project convert-records` keeps "records" as well. That is
  the second name that will not match.
- Nothing breaks for existing projects. Renaming the key would: projects have
  used it since 4.3, and it would need the old spelling accepted or a
  migration.

Recommendation: rename the term now and leave the key. Decide the key and the
command together with the open question about the word "record", since both
contain it.

What the rename touches: the `Subject` of two capabilities
(`cli/keep-a-records-fields-as-front-matter`,
`cli/convert-records-between-layouts`), which `tcw taxonomy rename` rewrites;
and a mention in `docs/changelogs/v4.3.0.md:38`, which describes a past release
and should stay as it is. The names of those two capabilities also contain
"record".

### Add `inheritance`, beside `override`

Recommendation: two entries, not one combined entry.

> **Inheritance.** What a project takes from its parents, through every level:
> their taxonomy, their capabilities and their shared configuration, as far as
> each parent link's `inherit` allows. An inherited object still belongs to the
> project that declared it and keeps that project's full identifier.
> (relatesTo: `parent-link`, `load-order`, `override`, `owning-project`)

Why this fits what the ledgers hold:

- No existing entry covers it. `parent-link` is the line in the configuration
  that names a parent, `load-order` is which project wins, and `override` is an
  object that replaces an inherited one. Each uses "inherit" and none defines
  it.
- They are different kinds of thing. Inheritance is a relation between
  projects; an override is one object in one project. The writing procedure
  asks for one entry per concept, linked by `relatesTo`.
- Inheritance also covers configuration
  (`tcw.capabilities/cli/inherit-configuration-from-parents`), where nothing is
  called an override. The configuration report also wants "override" kept for
  terms and capabilities only. A combined entry would be wrong for that half.
- `override` is already the `Subject` of two capabilities
  (`taxonomy/override-an-inherited-term`,
  `cli/see-how-a-project-is-assembled`). A combined entry would make both point
  at something broader than they mean.

A section title may still join the two terms: "Inheritance and Overrides".

### Change `override`

Its description says a field the override sets replaces the inherited value and
a list is replaced whole. Labels are the exception: they combine key by key
(guide line 225, and `tcw.capabilities/taxonomy/label-a-term`). Add that. Also
add `inheritance` to its `relatesTo`.

### Change `capability/subject`

It says a Subject points to "the single taxonomy term it is about". The guide
(line 279) and the capabilities themselves show it holds several. Change to
"the taxonomy terms it is about".

### Change four capability entries

- `capabilities/federate` ("Federate capabilities from another project") and
  `taxonomy/federate-shared-vocabulary` ("Federate shared vocabulary"): rename
  to "Inherit capabilities from parents" and "Inherit taxonomy from parents".
  Both bodies already say "inherit"; I found "federat" in no guide or skill, only in
  code comments in `tcw/store/base.py`. Give both the Subject `inheritance`;
  the first has no Subject, and the second names `namespace`, which is not what
  it is about.
- `capabilities/override-inherited`: has no Subject; add `override`.
- `capabilities/reset-an-override`: its Subject is only `capability`; add
  `override`.

### Considered and not proposed

- **Metadata**, **Drift**, **Front matter**, **Delegated**: no separate term.
  Each is defined by an existing entry or needed in one place only.
- **Ledger**: undefined, though 4 of the guides, the skills and the gate's
  messages use it. See question 2.
- **Deletions**: none. I searched docs, skills, tcw, .tcw, tests, examples and
  the README (not `docs/work/`) for the identifiers of `record-layout`,
  `override`, `state-file`, `capability/subject`,
  `capability-feature-association` and `taxonomy-feature-registry`. All are
  used. I did not check the rest of the ledgers.

## 5. Body wording

Most important first.

1. **Lines 377, 379, 780: "namespace folder" and "the `checkout` namespace".**
   `tcw.taxonomy/namespace` means `taxonomy`, `capabilities` or `work`. Here the
   word means a folder that groups capabilities, which is
   `tcw.taxonomy/organising-folder`. Use "organising folder". The option
   `--namespace` and the help text have the same clash (also cli.md:612 and
   620); that is a change to the tool, outside this item.
2. **Lines 596-605: how fields combine.** Omits that labels combine key by key,
   which only line 225 says. Add one sentence and a link to "Labels".
3. **Lines 268, 270, 274, 397: "metadata"** excludes the name at first, then is
   used loosely. Define it once in "Capability Metadata" and use it in "Metadata
   Layout" in place of "fields".
4. **Line 9: "the axis"** in the description of a full identifier. The
   registered word for that part is `namespace`.
5. **Lines 410-445 repeat the configuration reference**
   (`stores.md#record-layout`): the values, the default and who may set the
   key. Rule R3k gives those to the reference, and says a guide states no
   default. Keep what each layout looks like and why, and link.
6. **Lines 153-160 and 366-383 repeat cli.md**, "Where a child's folder goes",
   almost case by case. Cut each to a sentence and a link.
7. **Lines 911-920 repeat work.md**, "Built-in gates", which has the fuller
   list. Keep one sentence and the link. The part about inherited capabilities
   (lines 916-920) is not in work.md and should be added there.
8. **Lines 717-719: "its load order (the order its sources are read in …)"**
   paraphrases `tcw.taxonomy/load-order`. Say "load order" and link to the
   section.
9. **Line 626**: "A project in the middle that does not deliver it either sets
   `Delegated` itself, and the projects below it are asked in turn" reads as an
   unfinished "either … or". Reword.
10. **Line 261: "ledger (the project's set of capability records)"** is defined
    for capabilities only, while the heading above it and section 878 onward
    use it for both axes.

**Where "record" is hard to avoid.** The key `record-layout`, the command
`convert-records`, the skill `extras-sync-records`, and the quoted name "the
records gate" (lines 911, 955, 962, 964). Two other senses need care: the verb
(lines 154, 160, 366, 377, 381) can become "writes" or "sets", and "JSON
record" (lines 246, 761, 766, 848, 875) means a row of output, not a ledger
entry, so replacing it with "entry" would be wrong. Elsewhere "entry", "term"
or "capability" works.

## 6. Links that would break

From other files (searched the whole repository except node_modules, .git and
.venv):

- `docs/guide/linking-and-validation.md:132` -> `#where-a-records-fields-are-kept`
- `docs/guide/linking-and-validation.md:129` -> `#renaming-and-moving`: does
  not break, since that title stays.

Inside the guide:

- lines 146 and 272 -> `#where-a-records-fields-are-kept`
- line 278 -> `#leaving-a-status-to-the-projects-that-inherit-it`
- line 286 -> `#inheriting-and-overriding`
- line 290 -> `#from-a-request-to-the-records`
- line 909 -> `configuration.md#stages-and-their-bindings`: breaks if that
  guide is restructured as its report proposes; it should then point at
  "Procedures"
- lines 25-51, the Contents list, to be rewritten

Not a link, but affected: `tests/test_one_owner_per_fact.py:115-120` allows a
phrase shared by the layout section and `stores.md`, marked "removed when its
section is next edited". Rewriting the section means removing that exception.

If multi-repo.md renames "The load order", no link here breaks: this guide
links to that file without a heading.

## 7. Questions for the user

1. **Rename the term `record-layout` to "Metadata Layout" and leave the
   configuration key?** Recommendation: yes, with the key named in the first
   sentence. Changing the key would affect existing projects and belongs with
   the decision about "record".
2. **Should "Ledger" become a registered term?** It would mean "the set of
   terms or capabilities a project owns, as opposed to the store they are kept
   in". Recommendation: yes. The tool's messages already use it without a
   definition, and it could replace "the records" in most places. The risk is
   that it sits close to `store`.
3. **May the sections "A parent not on this machine" and "How records mark
   overrides" leave this guide?** Recommendation: yes, to multi-repo.md and
   cli.md, which already hold most of the text. The first has details that must
   go with it: the `partial:` line on an override, and exit code 7 for `set`,
   `reset` and `drift`.
