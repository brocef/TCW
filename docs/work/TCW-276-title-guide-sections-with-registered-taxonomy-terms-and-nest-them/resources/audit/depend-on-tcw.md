# Audit: docs/guide/depend-on-tcw.md

## 1. Verdict

The guide already fits the pattern and needs very little. All six sections tell
a plugin author what to do, so none needs a noun title from the taxonomy, and
six short sections in 118 lines need no nesting. I suggest renaming two titles
that say too little in a contents list, and changing nothing else.

## 2. Every section

The whole guide corresponds to one capability,
`tcw.capabilities/plugin/depend-on-tcw-from-another-plugin`. No single section
has a term or capability of its own.

| Current title | Explains, instructs or both | Proposed title | Term or capability | Action |
| --- | --- | --- | --- | --- |
| What you write | instructs | Declaring the dependency | none | rename: "write" does not say what |
| What your users do | instructs | What your users do | none | keep |
| Which versions to accept | instructs, with the reasons | Which versions to accept | none | keep |
| Using TCW from your plugin | both; mainly instructs | Using TCW from your plugin | none | keep, titled by its main purpose |
| Checking it | instructs | Testing your plugin | none | rename: "it" refers to nothing in a contents list |
| Codex and Pi | instructs | Codex and Pi | none | keep |

**Why "Using TCW from your plugin" is not split.** Its bullets on when the `tcw`
command arrives and whose version it has do explain how TCW behaves. But each
is there for what the author must do about it: check with `command -v tcw`, or
widen the range soon after a release. A split would make two very short sections
and separate the behavior from the advice.

The guide's own title, "Making a plugin that needs TCW", is a good
instructional title. Keep it. README.md:105 and README.md:452 repeat it.

## 3. Proposed table of contents

- Declaring the dependency
- What your users do
- Which versions to accept
- Using TCW from your plugin
- Testing your plugin
- Codex and Pi

This stays flat on purpose. Any parent would hold one or two short sections, or
separate steps an author reads in order.

## 4. Entries to add, change or delete

None is needed for this guide.

- **"Plugin" was considered and is not proposed.** `tcw taxonomy list` has no
  such term, and `tcw taxonomy search plugin` finds the word only in the skill
  terms. In this guide "plugin", "marketplace", "dependency" and "version range"
  are Claude Code's words with Claude Code's meanings, which the guide links to.
- **A side observation, not needed for the titles:** I read five of the
  capabilities under `plugin/`. Three have only `tcw.taxonomy/cli` as their
  Subject although they are mainly about the plugin:
  `depend-on-tcw-from-another-plugin`, `install-as-a-plugin` and
  `bootstrap-the-cli`. The other two (`refuse-a-shortened-stage-prompt` and
  `warn-when-skills-and-cli-versions-differ`) name `cli` and `skill`. If the
  audit of `ai-harness.md` finds its own reason for a "Plugin" term, meaning
  TCW's own plugin, these would be the capabilities to link to it. This guide
  alone does not justify it.
- **Nothing to delete.** I did not look for unused entries beyond the searches
  for plugin, depend, version, marketplace, harness, skill, install and range,
  so this is not a claim about the ledgers as a whole.

None of the agreed terms (Dynamic Prompting, Procedure, Binding, Inheritance)
applies here. No other report was in the folder when I wrote this one.

## 5. Body wording

No passage paraphrases a registered term or uses one wrongly. "Skill" is used in
the registered sense (`tcw.taxonomy/skill`), and "the `tcw` command" is a clear
name for `tcw.taxonomy/cli` for this reader; "CLI" would not improve it.

The word "record" does not occur in the guide, so that open question does not
affect it.

## 6. Links that would break

Only the guide's own contents list:

- docs/guide/depend-on-tcw.md:14 -> "What you write" (`#what-you-write`)
- docs/guide/depend-on-tcw.md:18 -> "Checking it" (`#checking-it`)

The other link inside the guide, line 10 -> `#codex-and-pi`, is unaffected. I
searched the repository, except node_modules, .git and .venv, for
`depend-on-tcw.md#` and for each heading's anchor, and found no link from
another file to a heading here. Links to the guide as a whole (README.md:105,
README.md:452, docs/development/use-cases.md:801, docs/changelogs/v4.5.0.md:35)
keep working.

One link goes the other way: line 85 points to `ai-harness.md#every-skill`. If
the audit of that guide renames "Every skill", line 85 has to change too.

**Moves:** none, in either direction. Line 116 links to the README for
installing TCW, which is what "Who owns each kind of fact" (R5) asks for. The
table in "Differences between harnesses" in `ai-harness.md` also says when the
command is installed, but briefly and for users; this guide says what a plugin
author must do about it.

## 7. Questions for the user

None. The two renames are small improvements in clarity; leaving both titles as
they are would also be consistent with the agreed pattern.
