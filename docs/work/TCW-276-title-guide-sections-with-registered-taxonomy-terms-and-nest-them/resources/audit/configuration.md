# Audit: docs/guide/configuration.md

The only other report in this folder when this was finished, `depend-on-tcw.md`,
proposes no terms and does not touch this guide. The terms reused here are those
in the brief.

## 1. Verdict

The guide is far from the pattern: almost every title that explains something
is a phrase rather than a noun, and eleven of its seventeen headings sit flat
at the top level. The groups in the suggested outline mostly hold, with four
corrections (section 3). The largest finding is about content: the repository's
own ownership rules say that most of "How hooks run" belongs in the
configuration reference, so the restructure should cut that text and link to
it, not spread it over new subsections.

## 2. Every section

"Instructs" means the reader is told how to do something. "Ref" is
`skills/configure/references/`.

| Line | Current title | Kind | Proposed title | From | Action |
| --- | --- | --- | --- | --- | --- |
| 49 | The `.tcw/` folder | explains | The `.tcw/` Folder, under Configuration Files | none (literal folder name) | rename, nest; cut the 3.x text at 69-85 to one sentence and a link to the migration guide |
| 87 | Your own files in `.tcw/` | both, mainly instructs | Keeping your own files in `.tcw/` | none | rename; becomes a sibling of the folder section |
| 174 | Every file says its format: `tcw-version` | explains | Format Version | `tcw.taxonomy/format-version` | rename, nest under Configuration Files; the key-naming rule (204-208) becomes one sentence, because Ref `work.md` owns it |
| 210 | Layers: the project's file and your own | explains | Configuration Layers | `tcw.taxonomy/config-layer` | rename and split: the order stays in the parent; the personal part (223-241) becomes Personal Configuration |
| 243 | What a project takes from its parents | explains | Inherited Configuration | `tcw.capabilities/cli/inherit-configuration-from-parents`; Inheritance (NEW, already proposed) | rename, nest, split: `--origin` (273-296) becomes Effective Configuration |
| 318 | When a parent is not on this machine | both, mainly explains | Missing Parents | none; "parent" is `tcw.taxonomy/parent-link` | rename, nest under Configuration Layers |
| 370 | Whose problem a mistake is | explains | Configuration Errors | none | rename, nest under Configuration Layers |
| 390 | Stages and their bindings | explains | Lifecycle Stages; Lifecycle Hooks; Bindings; Stage Prompts | `tcw.taxonomy/work-item/lifecycle-stage`, `tcw.taxonomy/work-item/lifecycle-hook`, Binding (NEW), Dynamic Prompting (NEW) | split four ways (section 3) |
| 440 | Skills that read your project's instructions | both, mainly explains | Dynamic Prompting, with Procedures and Configurable Skills under it | Dynamic Prompting (NEW), Procedure (NEW), `tcw.taxonomy/skill` | rename and split |
| 521 | How hooks run | explains | Lifecycle Hooks | `tcw.taxonomy/work-item/lifecycle-hook` | merge with the hook half of line 390; move the details out (section 3) |
| 571 | Declaring which documents track which changes | both, mainly explains | Documentation Entries | Documentation Entry (NEW); capability `tcw.capabilities/work/declare-which-documents-track-which-changes` | rename; cut the validation rules (593-608), which Ref `docs-sync.md` owns |
| 647 | Example: keeping git in step with each stage change (something your project adds) | instructs | Keeping git in step with each stage change | none | rename; "something your project adds" is already said by the first sentence |
| 654 | The commit hook | both | The commit hook | uses `lifecycle-hook` | keep |
| 711 | The configuration | instructs | The stage configuration | none | rename: "The configuration" says nothing inside a guide called Configuration |
| 759 | Pushing, if you want it | instructs | Pushing after each move | none | rename (optional; the old one is acceptable) |
| 773 | What the example does not do | explains | Limits of the example | none | rename |
| 792 | Keeping it to yourself | instructs | Keeping your personal files out of the repository | `tcw.taxonomy/personal-configuration` | move up beside Personal Configuration: most of it (817-833) is about personal files in general rather than the git example, and both places that link to it (line 171 and Ref `personal.md:47`) use it that way. Leave one sentence and a link in the example |

Rows: 17, matching the 17 headings.

## 3. Proposed table of contents

```text
# Configuration
## Configuration Files
### The `.tcw/` Folder
### Keeping your own files in `.tcw/`
### Format Version
## Configuration Layers
### Personal Configuration
### Keeping your personal files out of the repository
### Inherited Configuration
### Missing Parents
### Effective Configuration
### Configuration Errors
## Bindings
## Work Lifecycle
### Lifecycle Stages
### Lifecycle Hooks
## Dynamic Prompting
### Stage Prompts
### Procedures
### Configurable Skills
## Documentation Entries
## Keeping git in step with each stage change
### The commit hook
### The stage configuration
### Pushing after each move
### Limits of the example
```

No `####` earns its place in this guide.

### Where this differs from the first outline

1. **Bindings is its own section, before Work Lifecycle.** The text does not
   support placing it under Dynamic Prompting: `pre` and `post` entries are
   bindings too, and `when:` and `inherit: true` work in all of the lists. Put
   under prompting, it would make the hooks section depend on the prompting
   section for its own grammar.
2. **Lifecycle Hooks has no subsections for execution, environment and
   limits.** `docs/development/documentation.md:209` assigns those facts to the
   reference and leaves the guide "one paragraph on what hooks are for, and a
   link". I compared the two texts: the reference already states every fact in
   lines 526-566, so nothing is lost by cutting.
3. **Procedures is one section, not two.** The taxonomy and capabilities
   procedures differ from the work ones only in their key, their command and
   their refusal of `when:`. That is one sentence and the existing example.
4. **The git example stays at the top level, last.** It uses a stage prompt and
   a `post` hook together, so it belongs to neither parent and is easiest to
   follow after both.

Also: "Error Ownership" would suggest `owning-project`, which is about who may
change an object. The section covers a user-wide file that no project owns, so
"Configuration Errors" is safer. "Effective Configuration" is added because the
`--origin` output covers every layer, not only the inherited one.

### Where each paragraph goes

**"Stages and their bindings" (390-438)**

| Lines | Content | Goes to |
| --- | --- | --- |
| 392-393 | the table of stages, `tcw work lifecycle` | Lifecycle Stages |
| 393-394 | optional stages can be turned off | Lifecycle Stages, linking to `work.stages.*.enabled` |
| 396-397 | `prompt` | Stage Prompts; Lifecycle Stages keeps one sentence and a link |
| 398-399 | `pre`, `post` | Lifecycle Hooks |
| 401 | what a binding is | Bindings |
| 403-420 | the YAML example | split: `spec.prompt` to Stage Prompts, `implement.pre` and `completed.post` to Lifecycle Hooks |
| 422-427 | the kinds | Bindings: one sentence on what a kind is, and a link to Ref `work.md#binding-kinds` |
| 428-429 | `when:` | Bindings |
| 430-432 | `inherit: true` in general | Bindings; "a list without it replaces TCW's text" is repeated in Stage Prompts, where it matters |
| 432-433 | bindings never reach children | Bindings, once; delete the repeats at 157-159 (keep the advice there) and 512-513 |
| 436-438 | `skill:` in `post` and `pre` | Lifecycle Hooks |

**"Skills that read your project's instructions" (440-519)**

| Lines | Content | Goes to |
| --- | --- | --- |
| 442-446 | composed when needed; how each harness delivers it | opening of Dynamic Prompting, reworded so that composing comes first and dynamic context injection is named as Claude Code's way of delivering it |
| 448-461 | table of skills | Configurable Skills |
| 463-470 | links to each stage's default text | Stage Prompts |
| 472-473 | paragraphs per backend | opening of Dynamic Prompting |
| 475-493 | procedures and their example | Procedures |
| 495-498 | commands that print the text | opening of Dynamic Prompting |
| 500-501 | some rules stay TCW's | Configurable Skills |
| 502-510 | skills without a row | Configurable Skills; the links to the `search` and `audit-backlog` texts go to Procedures |
| 515-519 | reference links | Procedures |

**"How hooks run" (521-569)**

| Lines | Content | Goes to |
| --- | --- | --- |
| 523-524 | what a hook is | Lifecycle Hooks |
| 526-536 | order, refusal, `--force`, running again, `post` failure | Lifecycle Hooks: keep that a failing `pre` refuses the move, a failing `post` does not undo it, and `pre` hooks must be safe to run twice. The rest is in Ref `work.md#how-hooks-run` |
| 537-544 | folder, shell, Windows | cut; the reference has it |
| 545-552 | environment variables | cut; one sentence that a hook is told the item, the stage and the project, and a link |
| 553-557 | what a `generate:` script gets | opening of Dynamic Prompting: one sentence, and a link to Ref `work.md#what-a-generate-binding-gets` |
| 558-560 | request markers | opening of Dynamic Prompting: one sentence, and a link to the reference's section on them. They work in procedures as well as stage prompts |
| 561-566 | limits | one sentence with a link to Ref `work.md#hook-limits` in **both** Lifecycle Hooks and Dynamic Prompting. State no default: `documentation.md:183-189` names these two values as ones to remove |

That settles the shared variables and limits: neither guide section owns them,
so neither has to point at the other.

**Two statements to correct rather than move.** Line 563 says a script over the
output limit "contributes nothing", but the whole prompt fails with an error
(`tcw/work/resolve.py:401`, and the reference agrees). Lines 553-556 leave out
`TCW_HOOK_AXIS`, and do not say that `TCW_STAGE` is absent for a procedure.

### Overlap with other guides

- `multi-repo.md:334-412` covers a missing parent too, with the same
  `tcw work tags list` sample as lines 332-337. Keep the configuration case
  here, which is fuller, and have `multi-repo.md` link to it.
- No whole section should move to or from another guide.

## 4. Entries to add, change or delete

**Add**

- **Dynamic Prompting** (Feature; vocabulary: lifecycle-stage, Procedure,
  Binding): "Composing the instructions an agent reads from TCW's own text and
  the project's, at the moment they are needed, so a project changes what an
  agent is told without editing a skill."
- **Procedure** (Vocabulary): "One of TCW's named instructions that is not a
  lifecycle stage, such as `create-work`. A project can add to its text or
  replace it, but cannot add procedures."
- **Binding** (Vocabulary): "One entry in a stage's prompt or hook list, or in
  a procedure's list: it names one kind of source or command and may carry a
  condition on the item's tags." The brief's wording leaves out procedures.
- **Inheritance** (Vocabulary): the definition must cover `work.tags` and
  `work.jira`, not only taxonomy entries and capabilities, or it cannot support
  "Inherited Configuration".
- **Documentation Entry** (Vocabulary): "One document a project declares must be
  updated with a kind of change: its path, its trigger, and what to write
  there." It is a distinct concept with its own key and command, `configure-skill`
  already uses the phrase, and its two capabilities have no better Subject today
  than `project` and `cli`.

**Change**

- `tcw.taxonomy/work-item/lifecycle-hook`: narrow to `pre` and `post`, as
  agreed. Six entries point at it. Three stay right: `configure-skill`,
  `personal-configuration` and `configurable-work-lifecycle` (all taxonomy).
  `tcw.capabilities/work/configure-the-work-lifecycle` also stays right, and
  should gain Binding.
- `tcw.capabilities/work/configure-procedures` and
  `tcw.capabilities/work/run-a-procedure`: these two become wrong. Change their
  Subject to Procedure and their Feature to Dynamic Prompting.
- `tcw.capabilities/work/run-a-lifecycle-stage`: change its Feature to Dynamic
  Prompting, since it prints a stage's text.
- `tcw.taxonomy/configurable-work-lifecycle`: say that the text bound to a
  stage is Dynamic Prompting, so the two Features do not claim the same thing.
- `tcw.capabilities/work/declare-which-documents-track-which-changes` and
  `tcw.capabilities/work/read-the-documentation-gate-for-a-change`: Subject
  becomes Documentation Entry. The second calls them a "gate", but nothing is
  refused; rename it "Read the documentation entries for a change".
- `tcw.taxonomy/config-layer`: its description gives the files without their
  `.tcw/` folder.

**Delete:** none. I searched `docs/taxonomy`, `docs/capabilities`, `docs/guide`
and `skills` for links to the terms this guide uses (configuration layer,
lifecycle hook, configurable lifecycle, personal configuration, format version,
parent link, override, environment override), and did not check other terms.

**No entry proposed** for configuration file, missing parent, configuration
error or effective configuration: plain nouns are enough.

## 5. Body wording

1. **97-99**: "TCW already treats a `generate:` script as a hook" contradicts
   the narrowed term. Say that these scripts share the hooks' limits and folder,
   and that the names `TCW_HOOK_*` and `work.hooks` cover both.
2. **213**: each layer "overrides the one before it". `override` is registered
   for taxonomy entries and capabilities only. Say "wins over".
3. **523**: "A hook is a `command` binding" leaves out `skill:` entries in
   `post`. Use "lifecycle hook" at first mention, and agree the definition with
   the narrowed term.
4. **442-446**: the only name given to the idea is "dynamic context injection",
   which is one harness's delivery method. Use Dynamic Prompting.
5. **476-478**: defines procedures in passing; use the registered definition.
6. **58, 217**: "personal file" and "user-wide file" are defined 160 lines
   apart, and neither is tied to personal configuration.
7. **223-227**: "allowed list" is the reference's name for the personal keys;
   link to it there instead of defining it again.
8. **243-250**: use "inherits" and Inheritance in place of "takes from".
9. **574**: "documents that must move with its code"; use Documentation Entry.
10. **234**: "Environment overrides" is right; link the term's exact form once.

**The word "record".** Only line 460 uses it for a ledger entry ("how a
capability record is worded"), and "how a capability is worded" replaces it with
no loss. Lines 71, 152, 530 and 649 use it in its ordinary sense.

## 6. Links that would break

Inside the guide, besides the Contents list (31-47): 59 (Layers), 67, 660 and
819 (Your own files), 91 and 476 (Stages and their bindings), 99 (How hooks
run), 159 (What a project takes), 171 (Keeping it to yourself).

| From | Heading | Point it at |
| --- | --- | --- |
| `docs/guide/work.md:453` | Stages and their bindings | Lifecycle Hooks |
| `docs/guide/work.md:454` and `:466` | How hooks run | Ref `work.md#how-hooks-run`, because the detail they promise leaves the guide |
| `docs/guide/work.md:734` | the git example | new title |
| `docs/guide/jira.md:334` | the git example | new title |
| `docs/guide/ai-harness.md:180` | Skills that read your project's instructions | Configurable Skills |
| `docs/guide/taxonomy-and-capabilities.md:909` | Stages and their bindings | Procedures (already the wrong target today) |
| `docs/development/documentation.md:80` | Your own files in `.tcw/` | new title |
| `docs/development/documentation.md:206` | Every file says its format | Format Version |
| `docs/development/documentation.md:207` | What a project takes from its parents | Inherited Configuration |
| `docs/development/documentation.md:208` | Stages and their bindings | Bindings |
| `docs/development/documentation.md:209` | How hooks run | Lifecycle Hooks and Dynamic Prompting |
| `docs/development/documentation.md:213` | Layers | Configuration Layers |
| `docs/upgrading/migration-guide-2.8-to-3.0.0.md:26`, `:193`, `:1308` | the git example | new title |
| `skills/configure/references/stores.md:162` | the git example | new title |
| `skills/configure/references/work.md:245` | Your own files in `.tcw/` | new title |
| `skills/configure/references/personal.md:47` | Keeping it to yourself | new title |

Not links, but they name a heading in words: `examples/unary/README.md:142-143`,
and the visible link text in several rows above.

Three plans under `docs/work/` (TCW-196, lines 262 and 269; TCW-201, line 283)
name old headings. They are history, and the link test skips that folder.

**Tests that depend on the headings** (read, not run):

- `tests/test_git_example.py:233` holds the example's exact heading, and reads
  to the next `##`. Keeping the example at the top level means only the string
  changes. Its first `yaml` block must stay the full configuration.
- `tests/test_dynamic_skill_marker.py:124` splits on `## Skills that read your
  project's instructions`, and expects the skill table and every default-text
  link in that one section. Make it read all of `## Dynamic Prompting`.
- `tests/test_one_owner_per_fact.py:101-105` allows the copied "A hook is a
  command binding" paragraph. Remove the entry when the copy goes; a test fails
  on an entry that matches nothing.
- `tests/test_create_skills.py:134` needs the guide to keep naming both
  `procedures` keys and the link `work.md#capabilitiesprocedures`.

## 7. Questions for the user

1. **Should Bindings be a section of its own, or sit under Dynamic Prompting?**
   Recommendation: its own section, because hooks are bindings too.
2. **May the hook details leave this guide for the configuration reference?**
   Recommendation: yes. The ownership rules already say so and the reference
   already has every fact. The cost is that a reader of the guide follows a link
   to see the environment variables.
3. **Should Documentation Entry be registered?** Recommendation: yes, and drop
   the word "gate" from the capability that lists them.
