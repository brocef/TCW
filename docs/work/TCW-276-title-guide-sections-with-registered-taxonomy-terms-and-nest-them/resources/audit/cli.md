# Audit: docs/guide/cli.md

Other reports read: `configuration.md`, `depend-on-tcw.md`,
`taxonomy-and-capabilities.md`, and the proposed entries and questions of
`linking-and-validation.md`, `multi-repo.md`, `jira.md` and `web-viewer.md`.
No report on `work.md` or `ai-harness.md` existed yet. Their terms are reused, and no proposal here
contradicts them.

## 1. Verdict

The guide is far from the pattern. Its thirteen top-level sections are in an
arbitrary order, and several titles are whole sentences ("Commands never ask
questions"). They fall into four groups: commands, scope, objects, and the
output contract. Only one new term is needed for the rules every command
shares, **Output Contract**. The ledger already uses the phrase and never
defines it.

## 2. Every section

| Line | Current title | Kind | Proposed title | From | Action |
| --- | --- | --- | --- | --- | --- |
| 36 | How commands are named | explains | Command Names and Help | none; the naming rule is in `tcw.taxonomy/cli` | rename, nest under Commands |
| 54 | A mistyped or removed command gets a suggestion | explains | Command Suggestions | `tcw.capabilities/cli/get-a-suggestion-for-a-mistyped-command` | rename, nest under Commands; reduce the 3.x table (66-76) to one sentence and the link, since the migration guide has the exact lines |
| 78 | Running a command in another project's folder: `-C` | instructs | same | none needed (`tcw.capabilities/cli/run-a-command-as-if-started-in-another-folder`) | keep the title, nest under Commands |
| 113 | Standard output carries only the result | explains | Standard Output | none; ordinary computing term | rename, nest under Output Contract |
| 166 | Printing fewer rows: `--limit` | instructs | same | none | keep the title; becomes a sibling of Standard Output, which would otherwise have one child |
| 190 | Which projects a command covers: `--scope` and `--project` | explains (parent) | Scope | `tcw.taxonomy/scope` | rename |
| 200 | `--scope`: how far to look | both, mainly instructs | Choosing a scope: `--scope` | `tcw.taxonomy/scope` | rename |
| 248 | `--project`: one project of the scope | both, mainly instructs | Keeping one covered project: `--project` | `tcw.taxonomy/scope`, whose description covers `--project` | rename |
| 269 | A covered project that cannot be read | explains | Unavailable Projects | none; "unavailable" is the word in the warning and the JSON key | rename |
| 326 | Output records: `--json` | explains (parent) | JSON Output: `--json` | none | rename, nest under Output Contract |
| 336 | The keys of a record | explains | Object Keys | NEW `object` (section 4) | rename, `####`; takes in line 518's section and "How records mark overrides" from the taxonomy and capabilities guide |
| 367 | A listing of several projects | explains, by sample | Listing Several Projects | none | rename, `####` |
| 432 | A listing of one covered project | explains, by sample | Listing One Covered Project | none | rename, `####` |
| 473 | A listing without its parent | explains, by sample | Listing with a Missing Parent | none; "Missing Parents" is the configuration report's title for the same situation | rename, `####` |
| 518 | What a work item's record adds | explains | none | none | merge into Object Keys: it is one sentence |
| 523 | Standard error carries everything said to a person | explains | Standard Error | none; ordinary computing term | rename, nest under Output Contract |
| 542 | Commands never ask questions | explains | none | none | merge into Standard Input: three lines, and the reason that section exists |
| 548 | Long text is read from standard input | both, mainly explains | Standard Input | none | rename, nest under Commands |
| 581 | Where a child's folder goes: `--parent` and `--flat` | explains | Child Object Folders: `--parent` and `--flat` | `tcw.taxonomy/object-folder` | rename, nest under Objects |
| 623 | Naming an object | both, mainly instructs | same | none needed; the body uses `tcw.taxonomy/full-identifier` and `tcw.taxonomy/tcw-address` | keep the title, nest under Objects |
| 664 | Exit codes | explains | Exit Codes | none; ordinary computing term | change the capital, nest under Output Contract |
| 695 | Using the rules from a script | instructs | Calling `tcw` from a script | none | rename; "the rules" says nothing in a table of contents |

The page title, "The command line: output and exit codes", covers about half
of the page. Use "The Command Line". No link depends on it.

## 3. Proposed table of contents

```text
# The Command Line
## Commands
    ### Command Names and Help
    ### Command Suggestions
    ### Running a command in another project's folder: `-C`
    ### Standard Input
## Objects
    ### Naming an object
    ### Child Object Folders: `--parent` and `--flat`
## Scope
    ### Choosing a scope: `--scope`
    ### Keeping one covered project: `--project`
    ### Unavailable Projects
## Output Contract
    ### Standard Output
    ### Printing fewer rows: `--limit`
    ### Standard Error
    ### Exit Codes
    ### JSON Output: `--json`
        #### Object Keys
        #### Listing Several Projects
        #### Listing One Covered Project
        #### Listing with a Missing Parent
## Calling `tcw` from a script
```

Why this order:

- **Objects comes before Scope.** Scope and the output both rely on full
  identifiers, which today are explained near the end, at line 623.
- **JSON Output is last in its group** because its three samples take up 150
  lines and would bury Standard Error and Exit Codes.
- **Standard Input is under Commands**, not Output Contract, because it is
  about what a command is given.
- `####` is used once, where four sections describe one option.

### Text that should move or go

- **Refusing to change another project's object is stated three times**: lines
  108-111, 660-662 and 686-693. `multi-repo.md`, "Changing another project's
  objects", explains it in full. Keep the exit-code example at 682-693, and
  replace the other two with one sentence and a link.
- **`multi-repo.md:392-406` repeats "Unavailable Projects"**, warning texts
  included. This guide has the fuller list, so `multi-repo.md` should keep one
  sentence and a link. The rest of its section "A related project not on this
  machine" is about more than scope and stays there.
- **Lines 625-633 repeat "Full identifiers" in `linking-and-validation.md`.**
  Keep one sentence here. The accepted forms (635-658) stay, because rule R2
  gives this guide "how an object is named". The exact grammar stays in the
  linking guide.
- **From `taxonomy-and-capabilities.md`:** I agree with that report that "How
  records mark overrides" (757-771) belongs in Object Keys, and that its text
  about nested folders should become a link to Child Object Folders. Its
  bullet about the web app belongs in `web-viewer.md` instead.
- **From `jira.md`:** that report sends "Names of people" (line 504) here,
  because it is about the keys of `--json`. It also belongs in Object Keys.
- No whole section leaves this guide.

## 4. Entries to add, change or delete

**Add**

- **Output Contract** (Vocabulary, under `cli`): "What every `tcw` command
  promises a caller: only its result on standard output, everything said to a
  person on standard error, one versioned shape for `--json`, and one set of
  exit codes." `tcw.taxonomy/cli` says "one output contract" and
  `tcw.capabilities/cli/rely-on-one-output-contract` is named after it, but
  nothing defines it. Four test files use the phrase too.
- **Object** (Vocabulary): "A taxonomy entry, a capability or a work item: what
  a full identifier names, and what one project owns." The word is used
  throughout the guides and in the names `object-folder` and
  `cli/change-objects-only-in-the-project-that-owns-them`, but
  `tcw taxonomy show object` finds nothing. It also helps with the open
  question about "record", since "object" already replaces it wherever work
  items are included. The report on `linking-and-validation.md` proposes the
  same term independently. Use one definition; either wording will do.

**Reused from other reports**

- **Active project** (proposed by the `multi-repo.md` report): needed here, see
  section 5.
- **Finding** (proposed by the `linking-and-validation.md` report): lines 145,
  146 and 160-162 use the word for what `drift` and `validate` print.
- **Missing project** (proposed by the `multi-repo.md` report) is narrower than
  "Unavailable Projects": a missing project is not on this machine, while an
  unavailable one may be here with files that cannot be read. Both words are
  needed, so the title here should not become "Missing Projects".

**Rules that do not deserve a term**

- **Exit code, standard output, standard error, standard input:** general
  computing words that TCW does not redefine. The set of codes is part of
  Output Contract.
- **Covered project, unavailable project:** ordinary words once Scope is
  registered.
- **Never asking a question, `--limit`, suggestions:** behavior of commands,
  already described by capabilities.
- **Tracker key:** see question 2.

**Change**

- `tcw.taxonomy/cli`: it is out of date. It names `validate` and `serve` at the
  top level but not `migrate`, and says `tcw project` has six verbs when
  `tcw project --help` lists seven (`convert-records` is missing). Correct
  both, drop the count, and point to Output Contract instead of restating it.
- `tcw.capabilities/cli/choose-which-projects-a-list-or-show-command-covers`:
  has no Subject. Add `tcw.taxonomy/scope` (the `multi-repo.md` report says the
  same).
- `tcw.capabilities/cli/rely-on-one-output-contract`: add Output Contract as a
  Subject.

**Delete:** none proposed. I looked only at the entries this guide uses (`cli`,
`scope`, `full-identifier`, `tcw-address`, `owning-project`, `namespace`,
`object-folder`, `override`), and did not check the others for use.

## 5. Body wording

1. **612 and 620, "namespace folder".** `tcw.taxonomy/namespace` means
   `taxonomy`, `capabilities` or `work`. The folder meant here is an
   organising folder (`tcw.taxonomy/organising-folder`). The option
   `--namespace` has the same clash; changing it is outside this item.
2. **627-628, `<project>.<store>/<id-path>`.** The registered form, and the
   linking guide's, is `<project>.<namespace>/<id-path>`. Line 657, "of the
   wrong store", should say "in the wrong namespace".
3. **213-220, 346 and 357, "replace".** The registered word is "override".
   "Replace" is also inaccurate, because an override is combined with the
   inherited object field by field.
4. **544-545** says everything a command needs is an argument, an option or a
   file. The next section says long text comes from standard input. Merging the
   two sections must fix this.
5. **42-46** lists the `tcw project` commands without
   `tcw project convert-records`.
6. **The project a command runs in has several names:** "the project in that
   folder" (83), "the project it runs as" (108), "the active project" (293),
   "the project the command runs in" (318). `multi-repo.md` defines **active
   project**; use it, with a link. `tcw.taxonomy/project` says "current
   project" and should agree.
7. **320-324 and 362, `partial`.** The JSON key `partial: true` is unrelated to
   the capability status `Partial`, and the sample at 499-504 shows both in one
   row. Add a sentence saying so.
8. **108-111** describes `tcw.taxonomy/owning-project` without naming it. Say
   "the owning project".
9. **629-631** introduces "slug" as a nickname. `tcw taxonomy add --slug` uses
   the same word for the last part of a path, so say that the nickname applies
   to work items only.
10. **256-257** says messages are "quoted from `tcw/scope.py`", and 666-668
    describes exception classes. A user of the command line needs neither.

### "Record": two senses, plus the verb

**A taxonomy entry or capability**, the sense to be retired:

- 141 "the new record's full identifier", 142 "the record", 143 "the record
  first": say "entry or capability".
- 675 "removing a record another one depends on": say "an entry or
  capability". `tcw --help` has the same phrase in its text for code 3.

**One object's data in JSON output**, a different sense:

- Titles at 326, 336 and 518, already replaced in section 2.
- Body: 220, 252, 338, 344, 345, 346, 359, 362, 436, 478 and 520.
- Suggested word: **row**, which 170, 186 and 360 already use for output.
  "Entry" would be wrong, because it also means a taxonomy entry and an item of
  `statuses`. Lines 345 and 362 mix the two senses: 345 means the parent
  object, not its JSON.
- Hardest to avoid: the output of `show --json`, which is one object and not a
  listing. "Object" is the natural word, but JSON has its own "object" (328).
  "The item's JSON" or "its keys" works.

**The verb**, at 584, 612 and 678: "writes" or "sets" for the first two, and
"says" for the third.

## 6. Links that would break

From other files, no link breaks. The three links to headings in this guide
keep their targets:

- `docs/guide/linking-and-validation.md:58` -> `#naming-an-object` (kept)
- `docs/guide/linking-and-validation.md:239` -> `#exit-codes` (same anchor)
- `docs/guide/work.md:694` -> `#exit-codes` (same anchor)

Inside the guide, only the Contents list (13-34) needs rewriting. The link at
122 to `#naming-an-object` still works.

Not links, but affected:

- `docs/guide/multi-repo.md:425` names the heading "Which projects a command
  covers" in words. Make it a link to `cli.md#scope`.
- `docs/guide/cli.md:52` says "the exit-code table below". It still holds, but
  a link would be better.
- `tests/test_cli_guide.py:12` looks for the exact line `## Exit codes`. It
  must become `### Exit Codes`. The test reads every table row up to the next
  `##` heading, so no other table may follow Exit Codes inside Output Contract.
  The proposed order meets that, since JSON Output has no table.
- `tests/test_exit_code_tables.py` finds the first table whose first column
  starts with "Code". No change needed.
- Files under `docs/work/` name old headings. They are history.

If "How records mark overrides" moves here, its own report covers links to it.

## 7. Questions for the user

1. **Register Object as a term?** Recommendation: yes, as the
   `linking-and-validation.md` report also says. The guides use the word
   throughout without a ledger entry, and the decision about "record" needs an
   agreed word for all three kinds of object. The risk is that it is a general
   word, which the writing procedure warns against unless it has a meaning of
   its own here; it does.
2. **"Tracker key" or "ticket key"?** This guide uses "tracker key" (642, 655,
   676) for naming an item and "ticket key" (122, 128, 138) for output, and
   they are the same thing. Recommendation: "ticket key" everywhere in the
   guides, with no new term. The tool's own messages say "tracker key" in some
   places, and changing those is separate work.
