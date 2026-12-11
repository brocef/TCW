# Spec — Give each fact in the guides and skills one owner, and remove the copies

> **Decided by the user, 2026-12-10:** the configuration-key reference stays
> in `skills/configure/references/`, as TCW-75 decided
> (`tests/test_configuration_text_home.py:1-14`). No skill's main reference
> has ever lived outside `skills/`; the `configure` skill's links into
> `docs/guide/` are supporting detail. This spec therefore moves no file
> between `skills/` and `docs/guide/`: it removes copies in place, so each fact
> is written once and the other side links to it.
>
> **Decided by the user, 2026-12-10: the smaller scope.** This item fixes the
> five disagreements (D1–D5), adds the guards against new copies, writes the
> ownership rules into the contributor documentation, and rewords the
> documentation entries. It does **not** sweep the overlaps O1–O25 now. Design
> 1–4 describe where each fact belongs; they are applied to a section the next
> time that section is edited for another reason, steered by the reworded
> documentation entries. "Scope", after Design, records the choice and the
> comparison it was made on.

## Capability changes

None. Every capability keeps its meaning. The `configure` skill's record
(`tcw.capabilities/skills/configure`) says the skill "points me to the
document that covers each area of configuration … Each document says what the
setting does, shows its shape, and names the check to run afterwards". That
stays true, so its wording does not change.
`capabilities.yaml` declares nothing.

## Problem

The guides in `docs/guide/` are for people. The skills in `skills/`, with
their reference documents, are for agents (the configuration-key reference
is read by both). Many facts are written in more than one place, usually in
different words, and nothing keeps the copies the same. Each fact has to be
edited in two or three places, and when one place is missed an agent and a
person are told different things.

### Where the same facts are written twice

Checked on 2026-12-10 with the near-copy measure of Design 5.2 (method in
Notes). Four pairs reach its threshold of 0.8 today, besides the
"Version check" paragraph that 14 skills share on purpose:

- `skills/configure/references/work.md:277` and `docs/guide/configuration.md:320`
  (1.00, the same paragraph defining a hook);
- `skills/capabilities/SKILL.md:33` and `skills/taxonomy/SKILL.md:71` (0.84,
  the "Web editing" note);
- `skills/configure/references/projects.md:128` and `docs/guide/multi-repo.md:178` (0.83);
- `skills/configure/references/stores.md:94` and
  `docs/guide/taxonomy-and-capabilities.md:248` (0.82).

Most overlaps state the same facts in different words, which no measure of
wording catches:

| #   | Fact                                                                            | Agent-facing copy                                                                                                                  | Person-facing copy                                                                                |
| --- | ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| O1  | The `tcw-version` line, and the rule for writing key names                      | `skills/configure/references/work.md:27-49`                                                                                        | `docs/guide/configuration.md:58-91`                                                               |
| O2  | The five configuration layers and their order                                   | `skills/configure/references/personal.md:17-51`, `:63-97`                                                                         | `docs/guide/configuration.md:93-124`                                                              |
| O3  | `parents:`: its shape, `inherit` values, what passes down, load order           | `skills/configure/references/projects.md:36-79`; `skills/configure/references/work.md:51-61`                                     | `docs/guide/multi-repo.md:43-77`, `:124-165`                                                      |
| O4  | `children:`: its shape and the "must name the parent back" rule                 | `skills/configure/references/projects.md:81-120`                                                                                   | `docs/guide/multi-repo.md:79-122`                                                                 |
| O5  | Manifests: the two files, entry keys, error messages, the search order          | `skills/configure/references/projects.md:122-175`                                                                                  | `docs/guide/multi-repo.md:166-214`                                                                |
| O6  | `TCW_PROJECT_<ID>`                                                              | `skills/configure/references/projects.md:177-193`                                                                                  | `docs/guide/multi-repo.md:216-225`                                                                |
| O7  | Where `tcw project provision` may place a clone, and the ways past a refusal    | `skills/configure/SKILL.md:48-56`; `skills/configure/references/projects.md:195-207`; `skills/work/SKILL.md:148-166`              | `docs/guide/multi-repo.md:516-578`                                                                |
| O8  | A project moved over from 3.x                                                   | `skills/configure/references/projects.md:209-219`                                                                                  | `docs/guide/multi-repo.md:655-` and the 3.x migration guide                                       |
| O9  | Store `path` and `repository`, and where a store comes from                     | `skills/configure/references/stores.md:16-183`                                                                                    | `docs/guide/multi-repo.md:398-476`                                                                |
| O10 | `record-layout`                                                                 | `skills/configure/references/stores.md:86-119`                                                                                     | `docs/guide/taxonomy-and-capabilities.md:242-324`                                                 |
| O11 | The `work.jira` block, and what a parent passes down                            | `skills/configure/references/jira.md:1-56`                                                                                         | `docs/guide/jira.md:111-208`                                                                      |
| O12 | Stages, statuses and how a transition is chosen                                 | `skills/configure/references/jira.md:181-194`                                                                                      | `docs/guide/jira.md:210-231`                                                                      |
| O13 | `tcw validate --remote` against Jira                                            | `skills/configure/references/jira.md:196-`                                                                                         | `docs/guide/jira.md:233-266`                                                                      |
| O14 | Stage bindings, how hooks run, what a `generate:` script gets, hook limits      | `skills/configure/references/work.md:140-418`                                                                                      | `docs/guide/configuration.md:262-360`                                                             |
| O15 | Documentation entries                                                           | `skills/configure/references/docs-sync.md:1-49`; `skills/documentation-sync/SKILL.md:29-55`                                        | `docs/guide/configuration.md:362-415`                                                             |
| O16 | Exit codes                                                                      | `skills/work/references/commands.md:32-48`                                                                                         | `docs/guide/cli.md:473-502`                                                                       |
| O17 | Each command's options                                                          | `skills/work/references/commands.md:8-30`; `skills/taxonomy/SKILL.md:222-240`; `skills/capabilities/SKILL.md:217-`                 | each command's `--help`. `docs/guide/work.md:568-590` already names commands only and defers to `--help` |
| O18 | How an item is named and addressed                                              | `skills/work/references/commands.md:50-71`                                                                                         | `docs/guide/cli.md:433-472`; `docs/guide/work.md:40`, `:418-437`                                  |
| O19 | Inheriting and overriding taxonomy terms and capabilities                       | `skills/taxonomy/SKILL.md:165-216`; `skills/capabilities/SKILL.md:127-195`                                                        | `docs/guide/taxonomy-and-capabilities.md:348-516`                                                 |
| O20 | Installing the CLI and the plugin                                               | `skills/setup/references/install.md:1-80`                                                                                          | `README.md:56-123`                                                                                |
| O21 | First Jira setup and fixing the workflow                                        | `skills/setup/references/jira.md:1-80`                                                                                             | `docs/guide/jira.md:111-266`                                                                      |
| O22 | Tags: the registry that fails closed, tag inheritance, naming                   | `skills/work/references/tags.md`                                                                                                  | the `work.tags` key, `skills/configure/references/work.md:110-139`; `docs/guide/work.md` (tags)   |
| O23 | The stages and what each writes                                                 | `skills/work/SKILL.md:41-50`                                                                                                       | `docs/guide/work.md:84-95`                                                                        |
| O24 | What exit 5 and exit 7 mean                                                     | `skills/work/SKILL.md:148`, `:167`                                                                                                 | `docs/guide/cli.md:473-502`                                                                       |
| O25 | Moving a 3.x project to 4.0                                                     | `skills/setup/references/project.md:66-`                                                                                           | the 3.X to 4.0.0 migration guide (moved to `docs/upgrading/` by TCW-195)                          |

O22–O25 were added after the adversarial review of 2026-12-10. The table
does not claim to be the complete list (Risks, R4).

### Where the copies already disagree

| #   | Fact                                     | What differs                                                                                                                                                                                                                                                                                                                                                                                                                    | Which is right                                                                                                                   |
| --- | ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| D1  | `work.jira.inbox-query`                  | `skills/configure/references/jira.md:81-88` says the list offers the inbox tickets "and the tickets the query matches". `docs/guide/jira.md:276-279` says the list holds only tickets adopting would accept.                                                                                                                                                                                                                    | The guide. `tcw/work/jira/tickets.py:75-86` drops tickets in another Jira project, at another status, or already an item. Already filed as TCW-95. |
| D2  | Where provisioning may place a clone     | `skills/configure/SKILL.md:48-56` leaves out two things: that the repository may not sit in a hidden folder below the home folder, and that a personal-manifest entry needs a `repository`. `skills/configure/references/projects.md:199-204` states the second but not the first. `skills/work/SKILL.md:156-166` states both.                                                                                                          | `docs/guide/multi-repo.md:543-575`, which states both.                                                                           |
| D3  | Whether TCW needs Node.js                | `README.md:104-105` says Pi's git install adds Node.js packages "which support the TCW web app". That is literally true (Pi installs `package.json`'s dependencies, the web app's sources), but it reads as if the web app needs them. `README.md:120-121` says every command, `tcw serve` included, runs on Python alone, and `skills/setup/references/install.md:77-80` says Node.js is needed only by contributors.         | `install.md` and `README.md:120-121`. The web app ships prebuilt; `:104-105` is reworded to say so.                              |
| D4  | What a hook receives on a forced move    | `skills/configure/references/work.md:319-320` gives `TCW_FORCED` and `TCW_REASON` as table rows placed after a paragraph (`:315-318`). That breaks them off the variable table at `:306-313`, so they show as stray text.                                                                                                                                                                                                        | Both copies list the same variables; the reference's table is repaired. The "Binding kinds" table (`:232-243`) is broken the same way: a paragraph at `:238-241` splits off its `generate`, `skill` and `command` rows; it is repaired too.                                                          |
| D5  | How an item's folder is named            | `skills/work/references/commands.md:54` says "The folder is `<date>-<words>`", and its rename row says "the words after the date". In Jira mode the folder starts with the ticket key, as every folder under this repo's `docs/work/` does.                                                                                                                                                                                       | `docs/guide/work.md:437`: "its date (filesystem) or its ticket key (Jira)". TCW-94 covers this same mistake in a different file. |

Only D1, D2 and D5 are copies that drifted apart. D3 is a misleading sentence
inside one document, and D4 is a broken table; both are fixed here, but
neither is evidence that copying fails.

### What already pulls the other way

Two rules in this repo encourage copies:

- The documentation entry `skills/<component>/SKILL.md`, trigger
  `Skill-Driven-Component` (`.tcw/tcw-config.yaml:61-67`), says to "always
  update the matching skill whenever the component it drives changes — its CLI
  surface, …". An agent following it copies command options into skills.
- `tests/test_exit_code_tables.py:12-14` holds three copies of the exit-code
  table equal, rather than having one copy and links to it.

## Goals

1. Each kind of fact has exactly one owner (Design 1), and those rules are
   written down in the contributor documentation, where whoever next edits an
   overlapping section finds them. The existing overlaps O1–O25 are brought
   into line as their sections are next edited, not by this item.
2. The disagreements D1–D5 are gone, and the text left says the correct thing.
3. Every link from a skill, an agent definition or a guide to another document
   is checked by the suite, headings included.
4. New close copies fail the suite, and the documentation entries say that a
   skill links to facts instead of restating them.
5. The skills still lead an agent to the right action: every sentence removed
   from a skill is accounted for, and the evals that cover the changed skills
   pass as often as before.

## Non-goals

- Rewriting the guides for style, or fixing the defects TCW-41 lists inside
  `docs/guide/`. Those stay TCW-41's. Design 6 covers the order.
- Changing sample `tcw` output in the README or guides. That is TCW-192's, and
  TCW-193 tests it.
- Changing the CLI, its `--help` text or any message. Where a skill holds a
  fact `--help` lacks, the fact moves to a guide. `--help` is not extended here.
- Generating a skill from a guide, or the reverse.
- Capability records under `docs/capabilities/`. One of them,
  `docs/capabilities/cli/rely-on-one-output-contract/description.md`, holds an
  exit-code table held to `cli.md` by `tests/test_exit_code_tables.py`. Whether
  a record should hold a copy at all is a separate decision (Notes).
- The `ai-harness.md` table of skills (`docs/guide/ai-harness.md:109-152`). A
  one-line summary per skill, linking to the skill, is a pointer, not a copy.
- Moving files into `.tcw/prompts/` or `docs/development/`. That is TCW-195's.
- Moving the configuration-key reference out of `skills/configure/references/`
  (the user's decision, above). `tests/test_configuration_text_home.py` stays
  as it is.
- Sweeping the overlaps O1–O25 now (the user's decision, above). The one
  exception is O7, whose skill copies are cut to fix D2. The rest are brought
  into line by whoever next edits each section; no follow-up item is filed for
  them.
- The "Version check" paragraph shared by 14 `SKILL.md` files. Each skill must
  stand alone in every harness (`docs/lifecycle/harness.md`), so the copy is
  deliberate; the near-copy check allows it by name.

## Design

### 1. Who owns each kind of fact

These are the rules from the parent's `resources/design.md`, "One owner per fact",
numbered so the criteria below can refer to them. This item writes them,
with the test for R3 against R3x, the defaults rule, the "one sentence and a
link" rule and the table in 1a, into `docs/development/documentation.md`, the
rules document TCW-195 creates. That is where a contributor editing a guide,
a skill or the key reference is sent to by the documentation entries
(Design 5.3).

| Rule | Kind of fact                                                                                                         | Owner                                                                                 | Any other place holds                                                         |
| ---- | -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| R1   | A command's options, and what each option does                                                                       | the command's `--help`                                                                | the command's name, and the options the row's goal requires (for example `--scope up` for "include inherited terms", `--force --reason` for "get past a refusing gate") |
| R2   | Rules every command shares: output, exit codes and their meanings, naming an object                                  | `docs/guide/cli.md`                                                                   | a link                                                                        |
| R3   | Concepts, and behavior that no configuration key controls                                                            | `docs/guide/`                                                                         | a link, or one sentence and a link                                            |
| R3k  | Each configuration key: its shape, values, default, who may set it, and its exact error messages                    | the key reference, `skills/configure/references/*.md`, read by people and agents (TCW-75) | a link, or one sentence and a link                                            |
| R3x  | Exact behavior that a configuration key controls: the binding kinds a key accepts, how hooks run, what a hook or a `generate:` script receives, the request markers, hook limits, the Jira transition rule for a stage's `status`, the order a store's location is found from its keys, what `parents[].inherit` passes down, and the override variables | the key reference, next to the key that controls it                                   | a link, or one sentence and a link                                            |
| R4   | What only an agent needs: when to act, what to ask the user, what to decide, in what order, what to do on each exit code | the skill                                                                         | nothing. Guides do not hold agent procedure                                   |
| R5   | The pitch, installation, and the list of guides                                                                      | `README.md`                                                                           | a link                                                                        |
| R6   | Sample `tcw` output shown in the README and guides                                                                   | the example projects under `examples/`, once TCW-192 and TCW-193 have landed         | the sample block TCW-193 checks                                               |

**R3 against R3x, the test to apply:** if changing a configuration key
changes the behavior, the exact rules belong to the key reference (R3x); if no
key changes it, they belong to the guide (R3). The guide keeps why the
behavior exists and how it fits with the rest.

**Defaults:** a guide states no default value. It links to the key's heading,
which states the default (R3k). For example,
`docs/guide/configuration.md:352-354` ("300 seconds by default", "64 KiB by
default") becomes a link to `work.hooks.timeout` and `work.hooks.output-cap`.

**"One sentence and a link"** is for when an agent cannot sensibly take its
next step without the fact, such as "run `tcw validate` after any change" or
"exit 7 means a parent is not on this machine". The sentence states no detail
that could go stale on its own: no default value, error text, list of
options, or list of cases. Where the cases matter, the sentence says that
there are ways past and links to where they are listed.

### 1a. Which side owns each section of the key reference

Every section of the key reference that is not a single key's heading,
assigned by the test above:

| Section                                                                          | Owner, and why                                                                                   | The other side keeps                                   |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ | ------------------------------------------------------ |
| `work.md` "The format line and key names" (`:25`)                                | reference: `tcw-version` is a key (R3k)                                                          | `configuration.md` keeps why the line exists, and a link |
| `work.md` "What a parent passes down" (`:51`)                                    | reference: controlled by `parents[].inherit` (R3x)                                              | `multi-repo.md` and `configuration.md:126-145` keep the concept, and a link |
| `work.md` "Binding kinds" (`:226`), "Conditions: `when:`" (`:252`), "Keeping the layer below: `inherit: true`" (`:266`) | reference: what `work.stages.*.prompt`, `pre` and `post` accept (R3x)                 | `configuration.md:262-306` keeps an example and the concept, and a link |
| `work.md` "How hooks run" (`:275`), "What a `generate:` binding gets" (`:325`), the request markers (`:381`), "Hook limits" (`:395`) | reference (R3x). `configuration.md:358-360` already says "The full rules … are in work.md#how-hooks-run" | `configuration.md` keeps one paragraph on what hooks are for, and the link; the copied definition at `:320` goes |
| `work.md` "Procedures" (`:419`)                                                  | reference: `work.procedures.*` is a key (R3k)                                                    | the concept stays in `configuration.md`                |
| `jira.md` "Stages and statuses" (`:181`), including how a transition is chosen   | reference: controlled by `work.stages.*.status` (R3x)                                            | `docs/guide/jira.md:210-231` keeps the concept, and a link |
| `jira.md` "Checking the configuration against Jira" (`:196`)                     | guide: `tcw validate --remote` is a command's behavior that no key controls (R3)                 | the reference keeps "run `tcw validate --remote` after editing" (R4) and a link |
| `personal.md` "The layers, in order" (`:17`), "How the layers merge" (`:63`)     | guide: no key changes the order (R3), `docs/guide/configuration.md:93-124`                      | the reference keeps one sentence and a link            |
| `personal.md` `TCW_NO_PERSONAL_CONFIG` (`:52`), "Override variables" (`:98`)     | reference: variables that act as keys (R3x)                                                      | the guide links                                        |
| `personal.md` "Who may set each key" (`:204`)                                    | reference (R3k), tested by `test_configuration_text_home.py`                                     | —                                                      |
| `personal.md` "Seeing the result" (`:165`)                                       | skill: what to run after a change (R4)                                                           | —                                                      |
| `projects.md` "Where a related project is: the manifests" (`:122`)              | split: the entry keys and their error text are the reference's (R3k); the order TCW searches is the guide's, `multi-repo.md:166-214` (R3) | each links to the other                  |
| `projects.md` "Fetching a related project" (`:195`)                              | guide: where a clone may go is the command's rule, no key controls it (R3), `multi-repo.md:516-578` | the reference keeps one sentence and a link (O7)   |
| `projects.md` "A project moved over from 3.x" (`:209`)                           | guide: the migration guide and `multi-repo.md:655-` (R3)                                         | one sentence and a link                                |
| `stores.md` "A different folder" (`:16`), "Where a store comes from" (`:121`)    | reference: the order a location is found from `path` and `repository` (R3x)                      | `multi-repo.md:398-476` keeps the concept, and a link  |
| `stores.md` "What a project inherits is not a store key" (`:175`)                | guide (R3)                                                                                       | one sentence and a link                                |
| `docs-sync.md` "Two forms", "Setting the entries up with the user", "Common Mistakes" | skill: agent procedure (R4)                                                                  | —                                                      |

### Designs 2–4: where each overlap ends up

Designs 2, 3 and 4 describe where each overlap ends up once its section is
brought into line. Under the chosen scope this item carries out only the O7
part of Design 4 (which fixes D2); the rest is the target that a later edit
of each section applies. Nothing in 2–4 other than O7 is an acceptance
criterion of this item.

### 2. The configuration key reference and the topic guides

The key reference stays where it is: the six `skills/configure/references/*.md`
files, one entry per key, each with its `Shared:`, `Overridable:` or
`Personal only:` line, as `tests/test_configuration_text_home.py` enforces.
The guides already link there for every key
(`docs/guide/configuration.md:9-23`, `docs/guide/multi-repo.md:18-21`,
`docs/guide/jira.md:167-169`, `README.md:398`). TCW-195's folder map gives the
folder its own row, as the one place under `skills/` that people read too.

The overlaps O1–O6, O8–O14 and O22 are pairs of a key reference file and a
topic guide. Each is settled in place by Design 1 and the table in 1a:

- **The topic guide keeps the concept**: why the setting exists, how it fits
  with the others, a short example without default values. Where it restates
  a key's exact rules (R3k) or exact behavior a key controls (R3x), those go
  and a link to the reference's heading takes their place.
- **The key reference keeps the exact rules** (R3k, R3x). Where it explains a
  concept the topic guide already explains, the explanation goes and a link
  to the guide's section takes its place (R3).

When one side has a fact the other lacks, the fact moves to the side that
owns it, so nothing is lost. For example,
`skills/configure/references/projects.md:66-69` gives a `parents[1].inherit`
error message that `multi-repo.md` does not; it stays in the reference, and
`multi-repo.md` links to it.

No file moves and no heading in the key reference is renamed, so every
existing link and anchor into it keeps working, and nothing else changes: not
the `Configuration-Key-Change` entry's path (`.tcw/tcw-config.yaml:68-72`),
not `tests/test_shipped_text.py`, not the rows in `skills/README.md`, and not
the eval cases' path checks (`evals/evals.json:960`, `:1010`).

### 3. The command reference

`skills/work/references/commands.md` keeps:
- its goal-to-command table, cut to the command and the options the row's goal
  requires (R1). For example, it keeps "`tcw work advance <slug> --force
  --reason`" for getting past a refusing gate. It drops the full option lists
  in `:10-30`;
- the agent advice "on exit 3 from `advance`, read standard error … do not
  reach for `--force`" (`:46-48`).

Its exit-code table (`:32-45`) and its section on addressing an item
(`:50-71`) become links to `docs/guide/cli.md` (R2). The quick-reference
tables in `skills/taxonomy/SKILL.md:222-240` and
`skills/capabilities/SKILL.md:217-` are cut the same way. In
`skills/work/SKILL.md`, the exit 5 and exit 7 bullets (`:148`, `:167`, O24)
keep what the agent does on each code (R4) and link to `cli.md` for what the
code means (R2). Once only one copy is left, `tests/test_exit_code_tables.py:12-14`
drops `commands.md` from its list. `tests/test_documented_cli_surface.py`
keeps checking that every command and option still named in a skill exists.

### 4. The other overlaps

- **O7, where a clone may be placed:** `docs/guide/multi-repo.md:516-578`
  owns the rules and lists the ways past a refusal. `skills/configure/SKILL.md:48-56`,
  `skills/configure/references/projects.md:195-207` and
  `skills/work/SKILL.md:148-166` keep one sentence: report the refusal, do not
  retry, and offer the user the ways past it that the guide lists, with a
  link. The sentence does not list the cases. That removes D2.
- **O15, documentation entries:** `docs/guide/configuration.md:362-415` owns
  the concept, and `skills/configure/references/docs-sync.md` owns the
  `work.documentation` key. `skills/documentation-sync/SKILL.md` keeps only
  how to run the procedure.
- **O19, inheritance and overrides:** `docs/guide/taxonomy-and-capabilities.md:348-516`
  owns the rules. The two skills keep what an agent decides: when to write an
  override rather than change the parent, and what to report when a parent is
  not on this machine.
- **O20, installation:** `README.md:56-123` owns the install steps for people.
  `skills/setup/references/install.md` keeps its diagnosis procedure (checking
  who owns an existing `tcw` before replacing it, never `pip install` into a
  managed interpreter) and links to the README for the steps. D3 is fixed in
  the README.
- **O21, first Jira setup:** `docs/guide/jira.md` owns the facts.
  `skills/setup/references/jira.md` keeps its walk through the setup with the
  user, linking to the guide for each fact.
- **O22, tags:** the `work.tags` heading in the key reference owns the key's
  shape and that an unregistered tag is refused (R3k, R3x); `docs/guide/work.md`
  owns the concept. `skills/work/references/tags.md` keeps when an agent adds
  a tag and when it asks first (R4), and links for the rest.
- **O23, the stage table:** `docs/guide/work.md:84-95` owns which stages exist
  and what each writes. `skills/work/SKILL.md:41-50` keeps the agent's rule
  that every document is written through `tcw work path <slug> <stage>`, and
  links to the guide's table.
- **O25, moving a 3.x project:** the migration guide owns the steps.
  `skills/setup/references/project.md` keeps how to recognize a 3.x project
  and what to tell the user (R4), and links to the guide.

### 5. Guards against new copies

Three guards, each for a different failure:

1. **Every link is checked, headings included.** `link_problems`
   (`tests/test_docs_describe_3_0.py:205-232`) checks an `#anchor` only when
   the target is in `owned_paths()` (`:62-75`, `:223-224`). This item adds to
   `owned_paths()` every Markdown file under `skills/` and `agents/` and every
   file under `docs/guide/` (`web-viewer.md` included), and keeps everything
   already there: `README.md`, `AGENTS.md`'s worktree section, and the
   lifecycle prompt files (at `.tcw/prompts/lifecycle/` once TCW-195 has
   moved them). Widening `owned_paths()` also turns on the 2.x-vocabulary
   scan and the command-exists scan for the new files; that is intended. All
   three scans pass over the new files today (281 links, no problems; run by
   the reviewer on 2026-12-10). TCW-195's whole-repository link check (its
   Design 12) already reaches every file and checks that each linked file
   exists; with this widening it also checks the anchors of links into skills,
   agent definitions and every guide. A link from a skill to a guide is a
   relative path, as the skills already write it; installed copies of the
   plugin contain `docs/guide/` (Use cases, S-2).
2. **A check that catches close copies.** A test in
   `tests/test_one_owner_per_fact.py` measures how much of each paragraph's
   wording another paragraph repeats. Everything about it is fixed here, so
   it gives the same answer every run:
   - **Files:** every Markdown file under `skills/`, every file under
     `docs/guide/`, and `README.md`.
   - **Paragraphs:** text separated by blank lines; each list item is a
     paragraph of its own; fenced code blocks, table rows, headings and a
     leading YAML front matter block are left out. A paragraph of fewer than
     20 words is left out.
   - **Normalization:** lowercase; a Markdown link becomes its link text; the
     words are the runs of letters, digits and underscores, so backticks,
     emphasis, punctuation and spacing make no difference.
   - **Measure:** each paragraph becomes the set of its runs of 5 consecutive
     words. Two paragraphs score the number of runs they share divided by
     the number in the smaller set (the overlap coefficient). This was
     chosen over the plain Jaccard measure (shared runs divided by all runs
     in either) because a copy inside a longer paragraph scores low on
     Jaccard: `skills/configure/references/jira.md:189` against
     `docs/guide/jira.md:222` scores 0.20 on Jaccard and 0.76 on overlap.
   - **Pairs compared:** a skill paragraph against a guide paragraph, a
     README paragraph, and a paragraph in another skill file. Not two
     paragraphs in the same file, and not two guide paragraphs.
   - **Threshold:** 0.8. Today's scores fall 1.00, 0.84, 0.83, 0.82, then
     0.76, 0.75, 0.70; 0.8 sits in the widest gap near the top.
   - **Allowed pairs:** a list in the test, each with its reason. It holds
     the "Version check" paragraph of the 14 `SKILL.md` files (Non-goals),
     and the four close copies of the Problem section, each with the reason
     "not yet swept: removed when its section is next edited". Whoever
     removes one of those copies removes its entry; the test fails on an
     allowed pair that no longer reaches the threshold, so a stale entry
     cannot linger.
   - **Runtime budget:** under 5 seconds. Measured on 2026-12-10 over 998
     paragraphs: 0.03 seconds, using an index from each run of words to the
     paragraphs that hold it, so only paragraphs sharing a run are compared.
   - **What it cannot catch:** the same fact reworded. That is what the
     ownership rules and review are for.
3. **The documentation entries say to link, not copy.** In
   `.tcw/tcw-config.yaml`:
   - `Skill-Driven-Component` (`:61-67`) is reworded: update the matching
     skill when what an agent must *do* changes, and link to `--help` or a
     guide for what a command or key *is*.
   - `Guide-Topic-Change` (`:40-48`) gains one clause: link to the key
     reference for a key's exact rules and the behavior it controls rather
     than restating them.
   - `Jira-Change` (`:36-39`) gains the same clause, because
     `docs/guide/jira.md` is excluded from `Guide-Topic-Change` (`:48`) and
     holds O11–O13.
   - `Configuration-Key-Change` (`:68-72`) gains the matching clause: link
     to the topic guide for a concept rather than restating it.
   - Each reworded entry names `docs/development/documentation.md` as where
     the ownership rules are, and says to bring a section that already holds
     a copy into line when editing it.
   - `tests/test_repo_lifecycle.py` checks each new clause by a phrase, as it
     already checks one phrase of `Guide-Topic-Change` (`:131-136`).

Rejected:
- **No guard.** Three of the disagreements (D1, D2, D5) are copies that
  drifted with nothing checking them.
- **Generating skills from guides.** Skills and guides say different things
  to different readers. Generating one from the other would bring back the
  copying under another name.
- **`difflib.SequenceMatcher` for guard 2.** The same pair scored 0.15, 0.94
  or 0.80 depending on settings, and a full scan took about 45 seconds
  (review of 2026-12-10).

### 6. Order relative to other work

- **TCW-192 blocks this item** (already recorded). It rewrites sample output
  inside `README.md` and `docs/guide/*.md`, and this item starts from those
  files. R6 makes the example projects the owner of sample output, so this
  item never brings hand-written output back.
- **TCW-195 lands first.** It creates `docs/development/documentation.md`,
  which this item adds the ownership rules to, and writes the folder map and
  its coverage test. This item adds Markdown only in `tests/`, which TCW-195's
  `tests/**` row covers; the key reference is covered by its row for
  `skills/configure/references/*.md`, and the guides by its `docs/guide/**`
  row. Child 2 waits for TCW-195, because the rules document is TCW-195's
  file; child 1 does not. If guard 1 is written before TCW-195's move of the
  lifecycle prompt files, the owned-paths list names them at
  `docs/lifecycle/`, and whichever lands second updates it.
- **TCW-41** fixes defects inside the same guides. Its part 5 (a reference
  in `multi-repo.md` whose earlier sentence moved) and part 6 (splitting long
  headings in `multi-repo.md` and `work.md`) fall inside the O3–O9 ranges,
  and part 6 changes anchors that new links from skills will target. The
  widened anchor check (guard 1) makes either order safe: whichever lands
  second fixes any link the check reports. TCW-41's request is out of date
  (Notes).
- **TCW-95** decides whether the documentation or the code for `inbox-query`
  changes. If it lands first and has corrected the reference, D1 is done.
  If this item lands first, child 1 corrects the reference's sentence to say
  what the code does today, and adds a comment to TCW-95 saying so, which
  leaves TCW-95 only the question of whether the code should change.
- **TCW-94** fixes the `<date>` mistake in
  `skills/documentation-sync/references/release-notes-and-changelogs.md`. D5
  is the same mistake in `commands.md`, so it is fixed here.

### 7. Split into child items

Plan splits the chosen scope into two children, in this order:

1. **The disagreements:** D3 (README wording), D4 (the broken table in
   `skills/configure/references/work.md`), D5 (the folder name in
   `skills/work/references/commands.md`), D1 (in
   `skills/configure/references/jira.md`, unless TCW-95 has fixed it), and
   D2, by cutting the three skill copies of O7 (`skills/configure/SKILL.md`,
   `skills/configure/references/projects.md`, `skills/work/SKILL.md`) to one
   sentence and a link to `docs/guide/multi-repo.md`, as Design 4 says. It
   keeps the list of removed sentences (AC-11) and runs the evals of AC-9.
2. **The rules and the guards:** the ownership rules written into
   `docs/development/documentation.md` (Design 1), the three guards (Design
   5), and the reworded documentation entries (Design 5.3). It changes no
   skill text, so it runs no evals.

## Scope (decided by the user, 2026-12-10)

Two scopes were offered: the full sweep, which carries out Designs 2–4 for
every overlap in about seven children, and the smaller one, which fixes only
the disagreements, adds the guards and writes the rules down. The user chose
the smaller one. What it leaves: about 20 reworded overlaps, and the four
close copies on guard 2's allowed list, which can still drift until their
sections are next edited.

**Cost and benefit, as compared when the choice was made:**

- **Full sweep.** Cost: about seven child items of reading both sides of 25
  overlaps and cutting one side; around 21 paid eval runs (seven cases,
  three runs each); and the main risk this work carries, that a removed
  sentence was steering an agent. Benefit: every fact is written once now,
  including the reworded copies that guard 2 cannot see; D-style drift
  cannot open again for these facts.
- **Smaller alternative.** Cost: two small children and a few edits; few
  eval runs; almost no risk to agent behavior. Benefit: no new close copies
  get in, the documentation entries steer new writing, and the three real
  drifts are fixed. What it leaves: about 20 reworded overlaps that can still
  drift. The evidence of how often that happens is three drifts (D1, D2, D5)
  across 25 overlaps over the project's life so far.

## Abstraction litmus test

No new operation, and no operation changes. This item edits documentation in
place, adds tests, and changes one configuration file's documentation
entries. The backend interface (`tcw/work/backend.py`) and every command are
untouched.

## Use cases

- **UC-1 (a single project):** no cost. Nothing a project configures, runs or
  sees from the CLI changes. The disagreements a reader could hit are gone;
  each key's rules are still stated in two places until their sections are
  next edited.
- **UC-2, UC-3, UC-4, UC-6 (related projects):** the provisioning guidance
  (O7) is cut to one copy, which removes D2. The other guidance on parent
  links, manifests and stores (O3–O6, O8, O9) keeps its two copies for now.
- **UC-5 (a shared Jira project):** D1 is removed. The Jira overlaps
  (O11–O13) keep their two copies for now.
- **S-2 (which agent harness):** a skill that links to a guide works only if
  the guide is installed beside it. The installed plugin copies were checked
  on 2026-12-10: Claude Code (`~/.claude/plugins/cache/tcw/tcw/4.1.0/docs/guide`)
  and Codex (`~/.codex/plugins/cache/tcw/tcw/4.3.0/docs`) both contain
  `docs/`. Pi installs from a git clone of the whole repository (`README.md:96`)
  or from a local checkout (`README.md:100`). Its `package.json` declares only
  `skills` (`"pi": {"skills": ["./skills/*/SKILL.md"]}`), which loads the
  skills but does not limit which files are on disk. Pi was not installed on
  this machine, so the Pi case is an assumption (Risks, R2). An agent that
  reads only a stage prompt is not affected: stage prompts come from
  `tcw work stage prompt`, and this item changes no prompt text.
- **S-10 (things TCW does not own):** none. No file TCW reads or writes moves.

Checklist (`docs/use-cases.md:800-830`): 1–4 and 7–10 do not apply, because
no command, file format or key changes. 5: no assumption about who is present
changes. 6: answered under S-2 above.

## Acceptance criteria

The numbering is kept from the reviewed spec, so the review's references
still hold. AC-1 and AC-4 were dropped with the full sweep.

- **AC-1.** Dropped: the overlaps are not swept by this item (Scope).
- **AC-2.** D1–D5 are gone. For each one, the remaining text says what the
  "Which is right" column says, and no other skill, guide or README states the
  fact differently. D1 counts as done if TCW-95 has already fixed it. For D2,
  `skills/configure/SKILL.md`, `skills/configure/references/projects.md` and
  `skills/work/SKILL.md` each hold one sentence on a provisioning refusal and
  a link to `docs/guide/multi-repo.md`, and list none of the cases (Design 4,
  O7).
- **AC-3.** No file is added to or removed from `skills/configure/references/`
  or `docs/guide/`, and no heading in the key reference changes.
  `tests/test_configuration_text_home.py` passes unchanged.
- **AC-4.** Dropped: command option lists are not cut by this item (Scope).
- **AC-5.** `owned_paths()` holds every Markdown file under `skills/` and
  `agents/`, every file under `docs/guide/`, and everything it held before
  (Design 5.1); `test_the_scans_read_exactly_the_owned_documents` pins the
  new set. All the scans over it pass. A test shows the link check failing
  when a skill links to a guide file that does not exist, and when it links
  to a heading that does not exist.
- **AC-6.** The near-copy test of Design 5.2, with every parameter as stated
  there, passes with an allowed list holding the "Version check" paragraph
  and the four close copies of the Problem section, each with its reason. A
  test shows it failing on a skill paragraph copied from a guide, on one
  copied from another skill, on a copy wrapped inside a longer paragraph, and
  on an allowed pair that no longer reaches the threshold. It runs in under 5
  seconds.
- **AC-7.** The `Skill-Driven-Component`, `Guide-Topic-Change`, `Jira-Change`
  and `Configuration-Key-Change` entries say what Design 5.3 says, including
  where the ownership rules are, and `tests/test_repo_lifecycle.py` checks
  each new clause by a phrase. `tcw validate` passes, and `tcw work docs`
  prints them.
- **AC-8.** `test_docs_describe_3_0.py`'s owned set widens (Design 5.1).
  `test_exit_code_tables.py` is unchanged, because `commands.md` keeps its
  exit-code table until it is next edited. No test that names a file path
  changes, because no file moves. The whole suite passes when run as CI runs
  it (bare `pytest`).
- **AC-9.** Child 1 runs, before and after its change, the eval cases for the
  skills it changes: B11 (configure) and B1, B2, B9 (work). Only the
  with-skill arm is run, because the no-skill arm never reads skill text.
  Each case runs at least three times before and three times after, since one
  run gives no variance (`evals/run_evals.py:293`); the harness runs a case
  once per invocation, so this means three invocations. After passes at least
  as many runs per assertion as before. The results are recorded in the
  implement round. These runs cost money, so the child says so before running
  them. Child 2 changes no skill text and runs none.
- **AC-10.** No sample `tcw` output in `README.md` or `docs/guide/` was
  written by this item (R6). The diff adds no fenced output block that TCW-193
  does not check.
- **AC-11.** Child 1's implement round lists every sentence it removed from a
  skill, and for each, where the fact now lives (a heading in a guide, the key
  reference or `cli.md`) or why it is no longer true. Review checks each entry
  against the files. This is the main check that nothing an agent relied on
  was lost; AC-9 is the secondary one.
- **AC-12.** `docs/development/documentation.md` states the rules R1–R6 and
  R3x, the test for R3 against R3x, the defaults rule, the "one sentence and
  a link" rule, and the table of Design 1a, and says that a section holding a
  copy is brought into line when it is next edited. The reviewer checks it
  against Design 1 and 1a.

### Coverage

The axes are the ownership rules R1–R6 (Design 1; the R3 column covers R3,
R3k and R3x) and the guards G1–G3 (Design 5).

| AC    | R1                      | R2                 | R3                 | R4                 | R5                    | R6                                                   | G1 links     | G2 near-copy | G3 entries    |
| ----- | ----------------------- | ------------------ | ------------------ | ------------------ | --------------------- | ---------------------------------------------------- | ------------ | ------------ | ------------- |
| AC-2  | —                       | D5                 | D1, D2, D4         | O7's one sentence  | D3                    | n/a: no D concerns sample output                     | —            | —            | —             |
| AC-3  | —                       | —                  | `test_configuration_text_home.py` (R3k) | — | —            | —                                                    | —            | —            | —             |
| AC-5  | —                       | —                  | —                  | —                  | —                     | —                                                    | link tests, owned-set test | — | —           |
| AC-6  | —                       | —                  | —                  | —                  | —                     | —                                                    | —            | near-copy tests | —          |
| AC-7  | —                       | —                  | —                  | —                  | —                     | —                                                    | —            | —            | `test_repo_lifecycle.py`, `tcw validate`, `tcw work docs` |
| AC-8  | —                       | —                  | `test_docs_describe_3_0.py` | — | —                     | —                                                    | —            | —            | —             |
| AC-9  | —                       | evals B1, B2, B9   | eval B11           | evals B1, B2, B9, B11 | —                  | —                                                    | —            | —            | —             |
| AC-10 | —                       | —                  | —                  | —                  | —                     | review of the diff                                   | —            | —            | —             |
| AC-11 | —                       | removed-sentence list | removed-sentence list | removed-sentence list | —           | —                                                    | —            | —            | —             |
| AC-12 | rules document          | rules document     | rules document     | rules document     | rules document        | rules document                                       | —            | —            | —             |

A dash means that criterion has nothing to say about that rule. R1 is
checked only by AC-12, because this item cuts no option list. R4 has no test
of its own: whether a sentence is agent procedure is a judgment, so AC-11's
list and AC-9's evals are what check it.

## Risks

- **R1. Removing text can drop something an agent relied on.** Under the
  chosen scope, only the O7 copies in three skills are cut, plus the D1 and D5
  corrections. Mitigation: AC-11's list of removed sentences, checked at
  review, and AC-9's evals as a second check. No eval exercises provisioning
  refusals (O7), so for that change the list is the only check.
- **R1a. The overlaps left in place can still drift.** About 20 reworded
  overlaps and four close copies stay until their sections are next edited.
  Mitigation: the reworded documentation entries send whoever edits one of
  those sections to the ownership rules; guard 2 stops new close copies. The
  record so far is three drifts across 25 overlaps.
- **R2. Pi, assumed rather than checked.** If a Pi install carried only the
  files `package.json` names, every link from a skill to a guide would be
  broken under Pi. The README says Pi installs from a git clone, which brings
  the whole repository, but this was not checked on a real Pi install. The
  `configure` skill already links into `docs/guide/` today; check Pi at plan
  all the same.
- **R3. The key reference's double audience.** It sits under `skills/` but is
  read by people too. TCW-195 names it as the one exception in its folder map,
  so a later contributor does not move it into `docs/guide/` by rule.
- **R4. The overlap list may be incomplete.** It came from paragraph
  comparison plus reading section by section, and the review found four more
  (O22–O25). A fact restated in a single sentence can still be missed; guard 2
  catches only close copies.
- **R5. Links into guides make skills longer to use.** An agent has to open a
  second file to get a fact it used to have in front of it. This costs
  reading, not correctness, and "one sentence and a link" limits it.
- **R6. Collisions with TCW-41, TCW-95, TCW-192 and TCW-195.** All edit the
  same files. Design 6 sets the order; TCW-192 is recorded as a blocker.

## Notes

### Decided

- 2026-12-10, the user: the key reference stays in
  `skills/configure/references/` (no reversal of TCW-75); no folder is created
  under `docs/guide/`.

- 2026-12-10, the user: the smaller scope (Scope). The overlaps are brought
  into line as their sections are next edited.

### Pending

- Nothing.

### Answers to the review's questions

- **Who owns hook variables, the JSON a `generate:` script reads, and the
  Jira transition rule?** The key reference, under R3x: each is behavior a
  key controls.
- **Who owns the layer order?** The guide (`configuration.md:93-124`): no key
  changes it. The table of who may set each key stays in the reference (R3k).
- **May a guide keep a default value if it links to the key?** No. A guide
  states no default value (Design 1).
- **Does the near-copy test compare skill against skill?** Yes (Design 5.2).
- **Once TCW-195 has landed, what does guard 1 add?** Anchor checking for
  links into skills, agent definitions and every guide, and the vocabulary
  and command-exists scans for those files. TCW-195's check covers whether
  linked files exist.

### How the overlap scan was run

The close copies in the Problem section come from the measure of Design 5.2,
run by a throwaway script on 2026-12-10 (998 paragraphs, 0.03 seconds). The
earlier `difflib` scan named three different pairs; under the pinned measure,
`work.md:45` and `configuration.md:87` score 0.64, `projects.md:173` and
`multi-repo.md:273` 0.65, and `projects.md:126` and `multi-repo.md:176` 0.44
(its neighbor at `:128` and `:178` scores 0.83). The table was then built by
reading each skill reference against the guide sections its headings name,
and extended by the review.

### What was run against today's code

- `tests/test_configuration_text_home.py`, `tests/test_exit_code_tables.py`
  and `tests/test_documented_cli_surface.py` pass. They are the starting point
  for AC-3, AC-4 and AC-8; AC-3 expects the first to keep passing unchanged.
- `link_problems` and the other owned-document scans over the wider set of
  AC-5 pass (run by the reviewer, 2026-12-10).

### Separate changes, not this item

- TCW-41's request is out of date: its heading names no longer match
  `multi-repo.md`, and it is still marked blocked by a retired README
  rewrite. Refresh it before scheduling it next to this item.
- Whether a capability record should hold a copy of the exit-code table
  (`docs/capabilities/cli/rely-on-one-output-contract/description.md`).

### Revisions

- 2026-12-10, after the user kept the key reference in place: the move to
  `docs/guide/configuration-keys/` was removed.
- 2026-12-10, after an adversarial review (review-197): rule R3x and the
  Design 1a table; the defaults rule; O7's sentence; guard 2 pinned and
  measured (overlap of 5-word runs replaces `difflib`); guard 1 restated as a
  widening of `owned_paths()`; the `Jira-Change` entry; evals with the
  with-skill arm only, three runs, and B10; the removed-sentence list
  (AC-11); O22–O25; D3 and D4 reclassified; the TCW-41 order corrected; the
  split by reference file; and the Smaller alternative.
- 2026-12-10, after the user chose the smaller scope: the Smaller
  alternative section became Scope; Goals, Non-goals, Use cases, Risks and the
  split into children follow it; AC-1 and AC-4 are dropped, AC-3, AC-6, AC-8,
  AC-9 and AC-11 narrowed, and AC-12 (the rules document) added; guard 2 fails
  on an allowed pair that no longer reaches the threshold; Designs 2–4 are the
  target for later edits, except O7.
