# Audit: docs/guide/ai-harness.md

I read the reports on `configuration.md`, `depend-on-tcw.md` and
`taxonomy-and-capabilities.md`; no others were in the folder yet.

## 1. Verdict

The guide is close to the pattern. Seven of its ten sections tell a reader how
to do something, and their titles are mostly right. The work is in the two
reference sections: "Every skill" needs a noun title and real headings in place
of its five bold labels, and "Differences between harnesses" needs a noun title.
"AI harness" deserves a term.

## 2. Every section

| Line | Current title | Explains, instructs or both | Proposed title | Term or capability | Action |
| --- | --- | --- | --- | --- | --- |
| 25 | Before you start | instructs | same | none needed | keep |
| 44 | Everyday work | instructs (a table of what to type, and the parent of the next five) | same | none needed | keep |
| 59 | Plan a change | instructs | same | none needed (matches `tcw.capabilities/skills/commands-plan-work`) | keep |
| 79 | Drive it to completion | instructs | Drive an item to completion | none needed; "item" is `tcw.taxonomy/work-item` | rename: "it" refers to nothing in a contents list |
| 93 | Process the inbox | instructs | same | none needed; the inbox is `tcw.taxonomy/work-inbox` | keep |
| 103 | Pause and resume | instructs | same | none needed | keep |
| 112 | Work without you | instructs | Have work done without you | none needed | rename (optional): the old title does not say who works |
| 123 | Every skill | explains (reference tables) | Skills and Agents, with five children | `tcw.taxonomy/skill`; "agent" is a plain noun | rename, and split with headings |
| 172 | Giving skills your own instructions | both: says it is possible, then links | same | the body names Dynamic Prompting (NEW, already proposed) | keep the title, change the body |
| 183 | Differences between harnesses | explains | Harness Differences | `tcw.taxonomy/ai-harness` (NEW) | rename |

Rows: 10, matching the 10 headings.

**The guide's own title**, "Using TCW from an AI harness", is instructional and
uses the proposed term. Keep it. `README.md:21` and `:228` use the same words
for a section of the README.

### The bold labels should be headings

Yes. Lines 125, 135, 147, 155 and 164 each introduce their own table, so they
already work as headings, but nobody can link to them and they are missing from
the contents list. They are also styled in two ways: two run into a sentence and
three stand alone.

| Line | Bold label | Heading |
| --- | --- | --- |
| 125 | The three parts of TCW. | Core Skills |
| 135 | Everyday workflows | Workflow Skills (the old words are too close to "Everyday work") |
| 147 | Setting up and configuring | Setup and Configuration Skills |
| 155 | Extras | Extra Skills |
| 164 | Agents. | Agents |

The agents are not skills, so the parent has to name both. `###` is enough.

### "Giving skills your own instructions"

Keep it as a short section with an instructional title: a reader of this guide
arrives with that wish, not with the name of the mechanism. Do not title it
"Dynamic Prompting" too. The configuration guide owns the concept, and two
sections with one name would leave it unclear which is the full account.

The body should name the term in its first sentence and link it once, then link
the list of skills. Suggested text:

> TCW composes many of the instructions its skills give an agent from its own
> text and your project's, when they are needed. This is called
> [Dynamic Prompting](configuration.md#dynamic-prompting). With it you can add
> your team's rules to TCW's text, or replace it, without editing a skill: for
> example, what a spec must cover, how a new work item is filed, or how a
> capability is worded.
>
> [Configurable Skills](configuration.md#configurable-skills) lists the skills
> that support this, with the setting for each.

The configuration report proposes both headings. It points line 180 at
Configurable Skills only; I suggest both links, because the parent section is
where the idea is explained.

## 3. Proposed table of contents

```text
# Using TCW from an AI harness
## Before you start
## Everyday work
### Plan a change
### Drive an item to completion
### Process the inbox
### Pause and resume
### Have work done without you
## Skills and Agents
### Core Skills
### Workflow Skills
### Setup and Configuration Skills
### Extra Skills
### Agents
## Giving skills your own instructions
## Harness Differences
```

- "Harness Differences" stays one section. After its table come three short
  explanations of single rows, too short for headings.
- **Room for planned work.** TCW-270's plan (`plan/plan.md:138`) adds a command,
  keys and two settings to this guide, for an interface that exists only in
  Claude Code. That will probably want its own `##` section, named after the
  Feature that item already declares, `claude-code-interface`.

## 4. Entries to add, change or delete

### Add: AI Harness (`tcw.taxonomy/ai-harness`, Vocabulary)

> The program a person talks to a coding agent through, such as Claude Code,
> Codex or Pi. It loads TCW's skills, and it decides how a skill is started and
> how much happens without being asked.

It deserves a term for more than the title:

- TCW behaves differently by harness, so this is a distinction the product
  makes. `docs/development/use-cases.md:538` treats it as a situation every
  change is checked against ("Which agent harness").
- The word is used and never defined outside this guide. A search for "harness"
  in the README, `docs/guide`, `docs/capabilities`, `docs/taxonomy`, `skills`
  and `tcw` (Markdown files) finds it in 37 files, this guide among them, and nine of those are descriptions of
  capabilities. No taxonomy entry contains it.
- The name varies: "AI harness" here, "agent harness" at `README.md:113` and in
  `cli/install-from-pypi`, and "harness" alone elsewhere. The short form is fine
  after the first mention.

The word has a second meaning in `AGENTS.md`, `CONTRIBUTING.md` and `evals/`:
the program that runs the evaluations. "AI Harness" keeps the two apart.

Once it exists, add it to the Subject of `plugin/install-as-a-plugin`,
`plugin/bootstrap-the-cli` and
`plugin/warn-when-skills-and-cli-versions-differ`, which all describe what
differs by harness.

### The 19 skill terms: used, but only as a mirror

There are 19 skills, 19 terms named `<skill>-skill`, and 19 capabilities under
`skills/`, one to one. The terms are 19 of the taxonomy's 68 entries.

**What I searched:** every file in the repository except node_modules, .git and
.venv, for `tcw.taxonomy/<name>-skill` and `docs/taxonomy/<name>-skill`; then
the bare `-skill` names in the ledgers, code, tests, scripts, evals, skills and
development documents. **What refers to them:**

- The `Feature` field of each skill's own capability: 19 references.
- The `Feature` field of four more capabilities: `configure-writing-instructions`
  and `read-the-writing-instructions`, in both `capabilities/` and `taxonomy/`.
  They name the two `-create` skills.
- `relatesTo` in four terms: three skill terms naming another skill term, and
  `personal-configuration` naming `configure-skill`.
- The work items that added them (TCW-199, TCW-205, TCW-209), and
  `docs/changelogs/v2.2.0.md:205`, which records "one Feature per skill" as a
  deliberate choice.
- No guide, skill, test, script or TCW code names one, and no description links
  to one.

So they are **not unused, but they are redundant**. Each says in one sentence
what the skill's own description, its capability and this guide's table already
say. Adding a skill means writing all four. They are not words anybody uses to
talk about TCW, which is what the taxonomy is for.

**Recommendation: delete all 19 and keep `tcw.taxonomy/skill`.** The
capabilities under `skills/` stay: they say what each skill does for a user, at
a length the terms do not match. What would have to change with it:

- Their `Feature` becomes one new entry, **TCW Plugin** (below).
- The four writing-instructions capabilities take the Feature Dynamic Prompting,
  which describes them better than the name of a skill.
- `personal-configuration` drops its link to `configure-skill`.
- The three old work items would name entries that no longer exist. The guide on
  validation (`linking-and-validation.md:365`) says only unfinished items'
  `capabilities.yaml` files are checked. I did not check those items' stages in
  Jira, so confirm they are completed first.

What is lost: the terms' links to other vocabulary (such as `stage-prompt-skill`
to `lifecycle-stage`), which could be kept by adding those terms to each
capability's Subject.

**If the 19 are kept**, correct one name: `setup-skill` is called "TCW
Initialization Skill", though the skill, its folder and this guide all say
"setup".

### Add, only if the skill terms go: TCW Plugin (`tcw.taxonomy/tcw-plugin`, Feature)

> The package that gives an AI harness TCW's skills and, in Claude Code, its
> agents and its hooks.

Vocabulary: `skill`, `ai-harness`. The report on `depend-on-tcw.md` left this
open for this audit. The reason is that 19 skill capabilities would otherwise
have no Feature, and the five under `plugin/` name none that says "plugin"
(three have only `cli` as their Subject). If the skill terms stay, this entry is
useful but not needed.

### Reused from other reports

Dynamic Prompting, Procedure and Binding, as the configuration report defines
them. I disagree with none of the three reports.

### Considered and not proposed

- **Agent:** a general word used in its general sense.
- **Dynamic context injection:** Claude Code's own name for its own feature.
- **Reviewer** and **Backlog Auditor:** two names in one table. No capability
  describes these agents, though; I searched `docs/capabilities` for
  `backlog-auditor` and "`reviewer` agent". That is a gap in the capabilities,
  not a reason for terms.

## 5. Body wording

Most important first.

1. **Lines 174-177** paraphrase Dynamic Prompting. Use the text in section 2.
2. **Lines 198-201** give "dynamic context injection" as the only name for the
   idea. Say that TCW composes the text the same way everywhere (Dynamic
   Prompting), and that this is how Claude Code delivers it.
3. **Lines 198-201 overlap with `configuration.md:444-446`.** How each harness
   delivers the text belongs here, beside the table; the configuration guide
   should keep one sentence and a link to Harness Differences.
4. **Line 109**, "saves what resuming needs", and **line 143** describe a
   handoff (`tcw.taxonomy/work-item/handoff`). Say "writes a handoff: a note of
   what resuming needs", with a link to `work.md#handoffs`.
5. **Line 55**, "a work item's identifier", is the full identifier
   (`tcw.taxonomy/full-identifier`). Use the term and link it.
6. **Line 152**, "the text and commands attached to them", means stage prompts
   and lifecycle hooks. The plain wording may stay if it says "bound to", the
   word the configuration guide uses.
7. **Line 203**, "a Claude Code hook in the plugin", is correct, but readers
   also meet lifecycle hooks. Add "not one of your project's lifecycle hooks".

**The word "record".** Three lines use it for a ledger entry, and all can avoid
it: line 42 ("many records": "many terms and capabilities"), line 131 ("Keeps
the record of what users can do": "Keeps the project's capabilities") and line
132 ("one capability record": "one capability"). It cannot be avoided in the
skill's name `extras-sync-records` (lines 42 and 160), which belongs with that
open decision.

## 6. Links that would break

From other files (searched the whole repository except node_modules, .git and
.venv):

| From | Heading | Point it at |
| --- | --- | --- |
| `docs/guide/work.md:712` | Every skill | Workflow Skills, where `stage-prompt` and `stage-subagent` are listed |
| `docs/guide/depend-on-tcw.md:85` | Every skill | Skills and Agents |
| `README.md:103` | Differences between harnesses | Harness Differences |

Inside the guide:

- line 10 -> Differences between harnesses
- lines 17, 20, 21 and 23 in the Contents list, for the four renamed headings;
  the list also gains five entries

Going out: line 180 -> `configuration.md#skills-that-read-your-projects-instructions`
breaks when that guide is restructured. Change both guides together.

I found no test that names a heading of this guide.

## 7. Questions for the user

1. **Delete the 19 skill terms?** Recommendation: yes, replacing them with one
   TCW Plugin entry and keeping the 19 capabilities. It reverses a deliberate
   choice from version 2.2.0 and touches at least 23 capabilities, so I would do
   it as its own change, after the titles are settled.
2. **Register AI Harness?** Recommendation: yes, whatever is decided about the
   skill terms.
