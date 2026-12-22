# Audit: docs/guide/work.md

I read the reports on `configuration.md`, `depend-on-tcw.md` and
`taxonomy-and-capabilities.md` in full. The other six arrived while I was
writing; I read only the parts that touch this guide. Three points need
settling between guides; they are at the end of section 3.

## 1. Verdict

The guide is far from the pattern. No heading is a registered term as written,
and the only grouping is by file folder, by moving and by creating. It also uses
"move" for two different things: changing an item's stage, and moving its
folder. The registered term `transition` would separate them, but the guide
never uses it. Several passages repeat facts other guides own, so some of the
work is cutting text.

## 2. Every section

26 headings, in the guide's order.

| Line | Current title | Explains, instructs or both | Proposed title | Term or capability | Action |
| --- | --- | --- | --- | --- | --- |
| 44 | What a work item is | explains | **Work Items**, with children "Item Properties" and "Work Backends" | `tcw.taxonomy/work-item`; NEW `work-backend` | rename, split |
| 109 | The stages | explains | **Lifecycle Stages** | `tcw.taxonomy/work-item/lifecycle-stage` | rename |
| 164 | The item folder | explains | **Item Folders** | `tcw.taxonomy/object-folder` (a work item's case of it) | rename |
| 213 | Stage documents and rounds | both, mainly explains | **Stage Documents and Rounds** | `tcw.taxonomy/work-item/round` | keep, Title Case |
| 225 | Verdicts, `judges`, and when a verdict is stale | explains | **Verdicts** | NEW `work-item/verdict` | rename, move under Lifecycle Stages |
| 249 | Who records the qa verdict | explains | **QA Verdicts** | NEW `work-item/verdict` | rename, move under Lifecycle Stages |
| 264 | Handoffs | explains | **Handoffs** | `tcw.taxonomy/work-item/handoff` | keep |
| 274 | Comments | both | **Comments** | `tcw.taxonomy/work-item/comment` | keep; absorbs line 616 |
| 282 | `capabilities.yaml`: the records an item changes | explains | none | none | merge: 284-300 become a sentence and a link to the taxonomy and capabilities guide; 302-310 go to "Ledger Gate" |
| 312 | Moving an item | both, mainly explains | **Stage Transitions** | `tcw.taxonomy/work-item/transition` | rename |
| 323 | The next stage | explains | **Target Stages** | none; plain noun title | merge with line 331 |
| 331 | `--to`: a stage of your choosing | both | **Target Stages** | none | merge with line 323 |
| 341 | `--force` and `--reason` | both, mainly explains | **Forced Transitions** | `tcw.taxonomy/work-item/transition` | rename; the sentence on trace comments covers every move with a reason, so it goes to the opening of Stage Transitions |
| 387 | `--dry-run` | instructs | **Checking a move without making it** | none | rename |
| 395 | Discarding, and reopening a finished item | instructs | **Discarding and reopening an item** | none needed (matches `tcw.capabilities/work/discard-a-work-item`) | rename |
| 403 | Built-in gates | explains | **Built-in Gates**, with children "Ledger Gate" and "Completion Gate" | NEW `work-item/gate` | keep the title, split below it |
| 456 | After the move: `post` hooks, and exit code 6 | explains | **After a Transition** | `tcw.taxonomy/work-item/transition` | rename |
| 468 | Inbox items and tickets without an item | both, mainly explains | **Work Inbox** | `tcw.taxonomy/work-inbox` | rename, move under Lifecycle Stages |
| 482 | Creating and changing items | instructs | **Working with items**, with children for creating, finding and changing, and for parents and blockers | none needed | rename, split |
| 568 | Moving and renaming | instructs | **Moving and renaming an item's folder** | none needed (matches `work/move-a-work-item` and `work/rename-a-work-item`) | rename: "moving" alone is ambiguous here |
| 614 | Comments and tags | instructs | **Tagging items** | none needed (matches `tcw.capabilities/work/tag-a-work-item`) | split: the comment bullet merges into "Comments"; 620-645 mostly move (section 3) |
| 647 | Another project's items | instructs | none | `tcw.taxonomy/owning-project` | merge into multi-repo.md, "Changing another project's objects"; leave one sentence and a link |
| 661 | References, and what `tcw validate` reports | explains | none | `tcw.taxonomy/reference` | split: 663-666 go to "Setting parents and blockers", the rest moves to other guides (section 3) |
| 696 | Stage instructions and procedures | both, mainly explains | **Stage Instructions** | Dynamic Prompting (NEW) for how they are composed | split; most of it moves (section 3) |
| 722 | TCW never changes git state | explains | **Git State**, in cli.md | none; plain noun title | move (question 3) |
| 737 | Commands | explains (a lookup table) | **Commands** | `tcw.taxonomy/cli` | keep |

## 3. Proposed table of contents

```text
# The Work component
## Work Items
    ### Item Properties
    ### Work Backends
## Lifecycle Stages
    ### Verdicts
    ### QA Verdicts
    ### Stage Instructions
    ### Work Inbox
## Item Folders
    ### Stage Documents and Rounds
    ### Handoffs
    ### Comments
## Stage Transitions
    ### Target Stages
    ### Built-in Gates
        #### Ledger Gate
        #### Completion Gate
    ### Forced Transitions
    ### After a Transition
    ### Checking a move without making it
    ### Discarding and reopening an item
## Working with items
    ### Creating an item
    ### Finding and reading items
    ### Changing an item's properties
    ### Setting parents and blockers
    ### Moving and renaming an item's folder
    ### Tagging items
## Commands
```

Gates come before Forced Transitions because forcing means going past a gate.
The last paragraph of today's gates section (447-454, no gate checks that a
document was written) stays in the opening of "Built-in Gates".
The sample at 484-522 is one run covering new, list, show and edit. It must be
cut into marked blocks, one per new section, or stay whole in the opening of
"Working with items". The second is simpler.

### "Stage instructions and procedures" (696-720)

The dividing line: this guide says that a stage has instructions and how to
read them. The configuration guide's "Dynamic Prompting" says how the text is
put together and how a project changes it.

| Lines | Content | Goes to |
| --- | --- | --- |
| 698-699 | TCW ships instructions, a project adds its own | **stays**, with a link to Dynamic Prompting |
| 701-703 | `tcw work stage prompt <stage> [<item>]` prints them, for one item when given; runs no checks | **stays** |
| 319-321 | after a move, `advance` names the command that loads the next stage's text | stays in Stage Transitions, linking to Stage Instructions |
| 702 | "composed with this project's bindings" | Dynamic Prompting, "Stage Prompts"; here only the link |
| 703-706 | an agent reads all of it; a subagent loads it itself | cut: an agent's procedure belongs to the skills (rule R4), and the command prints this in its first line |
| 706-709 | the 28,000-character note, and Claude Code's limit of about 30,000 | ai-harness.md, "Differences between harnesses", as one sentence. No other guide or skill has it, so it must not simply be dropped |
| 709 | an empty item argument counts as no item | cut; also in `tcw.capabilities/work/run-a-lifecycle-stage` |
| 709-712 | the `stage-prompt` and `stage-subagent` skills | one sentence and the existing link to ai-harness.md |
| 713-715 | `tcw work lifecycle` | cut; line 111 already says it |
| 716-718 | `tcw work procedure` | Dynamic Prompting, "Procedures". The row in "Commands" stays, linked there |
| 719-720 | `tcw work docs` | the configuration guide's "Documentation Entries", which already covers it. The row in "Commands" stays |

What stays is about six lines. That is enough for a `###`, because a reader of
the stages needs to know the instructions exist. Dynamic Prompting should link
back to "Lifecycle Stages" for what a stage is.

`tests/test_documented_cli_surface.py:288-297` requires this guide to contain
`tcw work stage prompt`; it still will.

### Other text that should leave

- **661-694 (validation).** `linking-and-validation.md`, "What it checks",
  already has three of the four findings, and its table (line 415) has the
  fourth, `parent: decides`. Move there only what it lacks: the exact message
  `blocked-by references a missing item, …`. Lines 686-694 (exit codes for a
  project that is not here) belong to multi-repo.md and cli.md.
- **620-645 (inherited tags).** What a child inherits belongs to the
  configuration guide's "Inherited Configuration" and to the `work.tags` key in
  the reference. Keep registering and removing a tag, and one sentence with a
  link. The refused `tags rm` sample appears in no other guide, so move it
  rather than delete it.
- **195-211 (stray files).** The linking guide's table lists each finding. Keep
  what a folder may hold and the use of `resources/`.
- **559-566 (`--flat`)** repeats cli.md, "Where a child's folder goes".

### To settle between guides

1. **"Lifecycle Stages" is proposed in two guides.** This guide owns what the
   stages are. The configuration guide's section says how to change them, so I
   suggest an instructional title there: "Turning stages on and off".
2. **Hooks.** I agree that the configuration guide owns "Lifecycle Hooks". This
   guide therefore keeps only what a hook does to a move (a failing `pre` hook
   refuses it, a failing `post` hook does not undo it) and uses another title,
   "After a Transition".
3. **`capabilities.yaml`.** The taxonomy guide's proposed "Declared Changes"
   already shows the file and its keys, so it should own them. The detailed
   gate stays here, as that report also suggests, and gains its lines 916-920
   about inherited capabilities.

## 4. Entries to add, change or delete

**Add**

- **Gate** (`work-item/gate`, Vocabulary; relatesTo `transition`,
  `lifecycle-hook`): "A check TCW itself makes before a transition, which
  refuses the move when it fails. A check a project adds is a `pre` hook." Used
  throughout the guides and in the tool's own messages, with no entry. The
  exact sense matters because `advance --help` ("move past a refusing gate")
  and the trace comment ("Gate failures overridden") use it more loosely, for
  `pre` hooks as well.
- **Verdict** (`work-item/verdict`, Vocabulary; relatesTo `round`): "The result
  a `review` or `qa` stage ends in, accepted or rejected, about one
  implementation round. It is stale once a later implementation round exists."
  `round` and `lifecycle-stage` both use the word; neither says when a verdict
  stops counting, which is what decides a move.
- **Work backend** (`work-backend`, Vocabulary; relatesTo `store/adapter`,
  `jira-work-backend`): "Where a project keeps its work items' properties,
  requests and comments: files in the repository, or Jira." Three terms
  (`comment`, `transition`, `user-identity`) already use the phrase without a
  definition. `jira-work-backend` is the Feature for one of the two, and
  `store/adapter` is the internal interface, so neither covers it.

**Reused from other reports:** Dynamic Prompting, Procedure, Binding,
Documentation Entry, Adoption (this guide's lines 476-480), Object and Finding.

**Change**

- **`work-item/handoff` is wrong.** It says a handoff "is read and then
  deleted". `skills/work/SKILL.md:89` and
  `tcw/work/procedures/pause-work.md:48` say handoffs are never deleted and the
  newest wins. New last sentence: "Handoffs are kept; the newest one is read."
- **`work-item/transition`**: add "It never moves the item's folder. In a Jira
  project it is carried out by one of Jira's own workflow transitions." The Jira
  report proposes the same second sentence.
- **`work-item/round`**: shorten its verdict sentence to "Where the stage ends
  in a verdict, the round carries it", once Verdict exists.
- **`work-item/comment`**: "A forced move and a discard record their reason as
  one" is too narrow. Any move given a reason does (`tcw/work/advance.py`).
  `tcw.capabilities/work/comment-on-a-work-item` has the same wording.
- **`tcw.capabilities/work/declare-capability-changes-in-a-child-projects-ledger`**:
  its text says the project may be "a child or not", so the name is too narrow.
  Rename to `declare-capability-changes-in-another-projects-ledger`.
  `tests/test_ledger_3_0.py:25` names the present one.
- **`tcw.capabilities/work/manage-the-work-inbox`** has no Subject; add
  `tcw.taxonomy/work-item`.
- I agree with the configuration report's changes to `lifecycle-hook`, to the
  two procedure capabilities, and to the "documentation gate" name. The last
  matters more once Gate is registered.

**Delete:** none. I searched docs (not `docs/work/`), skills, tcw, tests,
examples and web for the identifiers under `work-item/`. `round`, `handoff` and
`comment` are named by no other entry, but the guide, the skills and the tool
all use the concepts, so they are not redundant.

**Considered and not proposed:** epic (one clause, "an item with children"),
trace comment (a comment), stage document, and target stage.

## 5. Body wording

1. **312-466: "move" for a change of stage**, in a guide that also has
   `tcw work move` for folders. Define "transition" once in the opening. After
   that "move to a stage" is fine, but a bare "move" is not.
2. **48-49, 95-102, 188-193: the item's file and folder** are described without
   "state file" or "object folder". The guide never says "state file".
3. **266-270: handoff.** The guide is right and the term is wrong (section 4).
4. **314-317** says only one command changes a stage, then names two. Say
   "`tcw work advance`, or its shorthand `tcw work discard`".
5. **242-247: "current verdict"**, with its four other states, should follow
   the new Verdict entry.
6. **405: "A gate is a check that must pass before an item moves into a
   stage"** also describes a `pre` hook, which 444 then treats as something
   else. Use the new definition.
7. **555-556: "epic"** is defined halfway down a list of options. Define it
   under Item Properties, beside `parent`.
8. **663: "references"** says "to other items". The registered `reference` also
   covers capabilities and terms. Say "are references" and link the term.
9. **716-717: procedures** are defined in passing. Use the Procedure term.
10. **528: 'see "Parents" below'** points at a bold word, not a heading. Link
    to "Setting parents and blockers".

**Where "record" is hard to avoid.** "The records gate" is the main case (160,
298, 305, 408): the tool prints `records gate:` in its refusals. Next are "the
other record layout" (422), tied to the `record-layout` key, and the ledger
entries in 134, 171-172, 297-310 and 412-438, where "entry" clashes with "an
entry of `capabilities.yaml`" (419, 424). There, say "the capability or term"
for the ledger side. The verb at 51, 227, 249, 344-345, 398 and 428 can become
"kept", "written" or "saved".

## 6. Links that would break

I searched the whole repository except node_modules, .git and .venv.

**From other files: none.** The only heading linked from outside is "Built-in
gates", and its anchor does not change with Title Case:

- `docs/guide/cli.md:675`: no change.
- `docs/guide/linking-and-validation.md:379` and
  `docs/guide/taxonomy-and-capabilities.md:916`: still work, but could point at
  the new "Ledger Gate".

**Inside the guide:**

- line 53 -> `#creating-and-changing-items`; point it at "Moving and renaming
  an item's folder"
- line 161 -> `#built-in-gates`: does not break
- lines 17-42, the Contents list, to be rewritten

**Links from this guide that break when configuration.md changes:** 453
(Stages and their bindings), 454 and 466 (How hooks run), 734 (the git example).
The configuration report gives their targets. Two more break if the Jira and AI
harness reports are accepted: 671 (Checking the workflow) and 712 (Every
skill). Their reports give the targets too. The AI harness report also asks for
a new link to this guide's `#handoffs`, which this outline keeps.

**Links without a heading whose subject would move:** `cli.md:621` ("describes
nested items") and `jira.md:390` (moving and renaming) name this guide as the
home of those facts, and it still is.

No test I found depends on this guide's headings.
`tests/test_documented_cli_surface.py:300-310` needs `tcw work advance`,
`tcw work discard` and `tcw work tickets adopt` to stay in the text. I read the
tests and did not run them.

## 7. Questions for the user

1. **May "the records gate" become "the ledger gate"?** Recommendation: yes, if
   Ledger is registered as the taxonomy report asks, and in the tool's messages
   in the same change. The outline assumes it. The messages are code, and
   `examples/unary/README.md:277` quotes one. If the answer is no, title that
   section "Declared Changes Gate".
2. **Should "transition" be the guide's word for changing an item's stage?**
   Recommendation: yes. The cost is that Jira uses it for its own workflow
   steps, so the Jira guide must write "Jira transition" for those, which its
   report already proposes.
3. **Should "TCW never changes git state" move to cli.md?** Recommendation:
   yes, as "Git State", beside "Commands never ask questions". It covers every
   command, including `tcw project provision` and `tcw validate`, and rules that
   every command shares belong to cli.md. The report on cli.md does not include
   it, so its outline would gain one section. This guide keeps one sentence and
   a link in Stage Transitions.
