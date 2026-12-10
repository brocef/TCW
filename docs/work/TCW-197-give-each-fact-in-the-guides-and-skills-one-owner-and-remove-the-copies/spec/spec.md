# Spec — Give each fact in the guides and skills one owner, and remove the copies

> **Read this first: this request reverses an earlier, tested decision.**
> TCW-75 made `skills/configure/references/` "the one place a configuration
> key is documented" (`tests/test_configuration_text_home.py:1-14`). The guides
> say so and link there for every key (`docs/guide/configuration.md:9-23`,
> `docs/guide/multi-repo.md:18-21`, `docs/guide/jira.md:167-169`), and so does
> the README's table of guides (`README.md:398`, "Configuration reference").
> This request, and the parent's `design.md`, put configuration keys in
> `docs/guide/` instead. This spec follows the request (Design 2). Plan must
> not start until the user confirms that reversal. Question 1 under Notes sets
> out the alternative and what it would cost.

## Capability changes

None. Every capability keeps its meaning. The `configure` skill's record
(`tcw.capabilities/skills/configure`) says the skill "points me to the
document that covers each area of configuration … Each document says what the
setting does, shows its shape, and names the check to run afterwards". That
stays true wherever the documents live, so its wording does not change.
`capabilities.yaml` declares nothing.

## Problem

The guides in `docs/guide/` are for people. The skills in `skills/`, with
their reference documents, are for agents. Many facts are written in both,
usually in different words, and nothing keeps the two copies the same. Each
fact has to be edited in two or three places, and when one place is missed an
agent and a person are told different things.

### Where the same facts are written twice

Checked on 2026-12-10. Some pairs are close to word for word; a scan
comparing paragraphs (method in Notes) rated these at 0.90 or more:
`skills/configure/references/work.md:45` and `docs/guide/configuration.md:87`;
`skills/configure/references/projects.md:173` and `docs/guide/multi-repo.md:273`;
`skills/configure/references/projects.md:126` and `docs/guide/multi-repo.md:176`.
Most pairs state the same facts in different words.

| #   | Fact                                                                            | Agent-facing copy                                                                                                                  | Person-facing copy                                                                                |
| --- | ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| O1  | The `tcw-version` line, and the rule for writing key names                      | `skills/configure/references/work.md:27-49`                                                                                        | `docs/guide/configuration.md:58-91`                                                               |
| O2  | The five configuration layers and their order                                   | `skills/configure/references/personal.md:17-51`                                                                                    | `docs/guide/configuration.md:93-124`                                                              |
| O3  | `parents:`: its shape, `inherit` values, what passes down, load order           | `skills/configure/references/projects.md:36-79`                                                                                    | `docs/guide/multi-repo.md:43-77`, `:124-165`                                                      |
| O4  | `children:`: its shape and the "must name the parent back" rule                 | `skills/configure/references/projects.md:81-120`                                                                                   | `docs/guide/multi-repo.md:79-122`                                                                 |
| O5  | Manifests: the two files, entry keys, error messages                            | `skills/configure/references/projects.md:122-175`                                                                                  | `docs/guide/multi-repo.md:166-214`                                                                |
| O6  | `TCW_PROJECT_<ID>`                                                              | `skills/configure/references/projects.md:177-193`                                                                                  | `docs/guide/multi-repo.md:216-225`                                                                |
| O7  | Where `tcw project provision` may place a clone, and the ways past a refusal    | `skills/configure/SKILL.md:48-56`; `skills/configure/references/projects.md:195-207`; `skills/work/SKILL.md:148-166`              | `docs/guide/multi-repo.md:516-578`                                                                |
| O8  | A project moved over from 3.x                                                   | `skills/configure/references/projects.md:209-219`                                                                                  | `docs/guide/multi-repo.md:655-` and the 3.x migration guide                                       |
| O9  | Store `path` and `repository`                                                   | `skills/configure/references/stores.md:16-183`                                                                                    | `docs/guide/multi-repo.md:398-476`                                                                |
| O10 | `record-layout`                                                                 | `skills/configure/references/stores.md:86-119`                                                                                     | `docs/guide/taxonomy-and-capabilities.md:242-324`                                                 |
| O11 | The `work.jira` block, and what a parent passes down                            | `skills/configure/references/jira.md:1-56`                                                                                         | `docs/guide/jira.md:111-208`                                                                      |
| O12 | Stages, statuses and how a transition is chosen                                 | `skills/configure/references/jira.md:181-194`                                                                                      | `docs/guide/jira.md:210-231`                                                                      |
| O13 | `tcw validate --remote` against Jira                                            | `skills/configure/references/jira.md:196-`                                                                                         | `docs/guide/jira.md:233-266`                                                                      |
| O14 | Stage bindings, how hooks run, what a `generate:` script gets                   | `skills/configure/references/work.md:140-394`                                                                                      | `docs/guide/configuration.md:262-360`                                                             |
| O15 | Documentation entries                                                           | `skills/configure/references/docs-sync.md:1-49`; `skills/documentation-sync/SKILL.md:29-55`                                        | `docs/guide/configuration.md:362-415`                                                             |
| O16 | Exit codes                                                                      | `skills/work/references/commands.md:32-48`                                                                                         | `docs/guide/cli.md:473-502`                                                                       |
| O17 | Each command's options                                                          | `skills/work/references/commands.md:8-30`; `skills/taxonomy/SKILL.md:222-240`; `skills/capabilities/SKILL.md:217-`                 | each command's `--help`. `docs/guide/work.md:568-590` already names commands only and defers to `--help` |
| O18 | How an item is named and addressed                                              | `skills/work/references/commands.md:50-71`                                                                                         | `docs/guide/cli.md:433-472`; `docs/guide/work.md:40`, `:418-437`                                  |
| O19 | Inheriting and overriding taxonomy terms and capabilities                       | `skills/taxonomy/SKILL.md:165-216`; `skills/capabilities/SKILL.md:127-195`                                                        | `docs/guide/taxonomy-and-capabilities.md:348-516`                                                 |
| O20 | Installing the CLI and the plugin                                               | `skills/setup/references/install.md:1-80`                                                                                          | `README.md:56-123`                                                                                |
| O21 | First Jira setup and fixing the workflow                                        | `skills/setup/references/jira.md:1-80`                                                                                             | `docs/guide/jira.md:111-266`                                                                      |

The table lists every overlap found. It does not claim to be the complete
list (Risks, R4).

### Where the copies already disagree

These are defects today, and the strongest evidence that copying does not
work.

| #   | Fact                                     | What differs                                                                                                                                                                                                                                                                                                                                                                                                                    | Which is right                                                                                                                   |
| --- | ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| D1  | `work.jira.inbox-query`                  | `skills/configure/references/jira.md:81-88` says the list offers the inbox tickets "and the tickets the query matches". `docs/guide/jira.md:276-279` says the list holds only tickets adopting would accept.                                                                                                                                                                                                                    | The guide. `tcw/work/jira/tickets.py:75-86` drops tickets in another Jira project, at another status, or already an item. Already filed as TCW-95. |
| D2  | Where provisioning may place a clone     | `skills/configure/SKILL.md:48-56` leaves out two things: that the repository may not sit in a hidden folder below the home folder, and that a personal-manifest entry needs a `repository`. `skills/configure/references/projects.md:199-204` states the second but not the first. `skills/work/SKILL.md:156-166` states both.                                                                                                          | `docs/guide/multi-repo.md:543-575`, which states both.                                                                           |
| D3  | Whether TCW needs Node.js                | `README.md:104-105` says Pi's git install adds Node.js packages "which support the TCW web app". `README.md:120-121` says every command, `tcw serve` included, runs on Python alone, and `skills/setup/references/install.md:77-80` says Node.js is needed only by contributors.                                                                                                                                                      | `install.md` and `README.md:120-121`. The web app ships prebuilt.                                                                |
| D4  | What a hook receives on a forced move    | `skills/configure/references/work.md:319-320` gives `TCW_FORCED` and `TCW_REASON` as table rows placed after a paragraph (`:315-318`). That breaks them off the variable table at `:306-313`, so they show as stray text.                                                                                                                                                                                                        | `docs/guide/configuration.md:336-343`.                                                                                           |
| D5  | How an item's folder is named            | `skills/work/references/commands.md:54` says "The folder is `<date>-<words>`", and its rename row says "the words after the date". In Jira mode the folder starts with the ticket key, as every folder under this repo's `docs/work/` does.                                                                                                                                                                                       | `docs/guide/work.md:437`: "its date (filesystem) or its ticket key (Jira)". TCW-94 covers this same mistake in a different file. |

### What already pulls the other way

Two rules in this repo encourage copies:

- The documentation entry `skills/<component>/SKILL.md`, trigger
  `Skill-Driven-Component` (`.tcw/tcw-config.yaml:61-67`), says to "always
  update the matching skill whenever the component it drives changes — its CLI
  surface, …". An agent following it copies command options into skills.
- `tests/test_exit_code_tables.py:12-14` holds three copies of the exit-code
  table equal, rather than having one copy and links to it.

## Goals

1. Each kind of fact has exactly one owner (Design 1), and the repo follows
   that rule for every overlap in O1–O21.
2. The five disagreements D1–D5 are gone because only one copy is left, and
   the left copy is the correct one.
3. Every link from a skill or a guide to another document is checked by the
   suite, so moving text cannot leave an agent with a broken link.
4. The documentation entries say that a skill links to facts instead of
   restating them, so new copies stop being written by default.
5. The skills still lead an agent to the right action: the evals that cover
   `configure` and `setup` pass as well as they did before the change.

## Non-goals

- Rewriting the guides for style, or fixing the defects TCW-41 lists inside
  `docs/guide/` (misplaced sentences, wrong-way references, overloaded
  headings). Those stay TCW-41's. Design 6 covers the order.
- Changing sample `tcw` output in the README or guides. That is TCW-192's, and
  TCW-193 tests it.
- Changing the CLI, its `--help` text or any message. Where a skill holds a
  fact `--help` lacks, the fact moves to a guide (Design 1, R3). `--help` is
  not extended here.
- Generating a skill from a guide, or the reverse.
- Capability records under `docs/capabilities/`. One of them,
  `docs/capabilities/cli/rely-on-one-output-contract/description.md`, holds an
  exit-code table. It is a record of what users can do, not a skill or a
  guide, and stays held to `cli.md` by `tests/test_exit_code_tables.py`.
- The `ai-harness.md` table of skills (`docs/guide/ai-harness.md:109-152`). A
  one-line summary per skill, linking to the skill, is a pointer, not a copy.
- Moving files into `.tcw/prompts/` or `docs/development/`. That is TCW-195's.

## Design

### 1. Who owns each kind of fact

These are the rules from the parent's `design.md`, "One owner per fact",
numbered so the criteria below can refer to them.

| Rule | Kind of fact                                                                                                         | Owner                                                                                 | Any other place holds                                                         |
| ---- | -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| R1   | A command's options, and what each option does                                                                       | the command's `--help`                                                                | the command's name, and at most the option that decides which command to run |
| R2   | Rules every command shares: output, exit codes, naming an object                                                     | `docs/guide/cli.md`                                                                   | a link                                                                        |
| R3   | Concepts, configuration keys (shape, default, who may set it, error messages), and how TCW behaves                  | `docs/guide/`. Configuration keys go in the key reference of Design 2                 | a link, or one sentence and a link                                            |
| R4   | What only an agent needs: when to act, what to ask the user, what to decide, in what order, what to do on each exit code | the skill                                                                         | nothing. Guides do not hold agent procedure                                   |
| R5   | The pitch, installation, and the list of guides                                                                      | `README.md`                                                                           | a link                                                                        |
| R6   | Sample `tcw` output shown in the README and guides                                                                   | the example projects under `examples/`, once TCW-192 and TCW-193 have landed         | the sample block TCW-193 checks                                               |

"One sentence and a link" is allowed. It is for when an agent cannot sensibly
take its next step without the fact, such as "run `tcw validate` after any
change" or "exit 7 means a parent is not on this machine". The sentence states
no detail that could go stale on its own: no default value, error text, list
of options, or list of cases.

### 2. Where the configuration key reference goes

The key-by-key sections of the six `skills/configure/references/*.md` files
move into `docs/guide/configuration-keys/`, one file per area, keeping the
same file names and the same `##` and `###` headings:

| From                                         | To                                                |
| -------------------------------------------- | ------------------------------------------------- |
| `skills/configure/references/work.md`        | `docs/guide/configuration-keys/work.md`           |
| `skills/configure/references/jira.md`        | `docs/guide/configuration-keys/jira.md`           |
| `skills/configure/references/stores.md`      | `docs/guide/configuration-keys/stores.md`         |
| `skills/configure/references/projects.md`    | `docs/guide/configuration-keys/projects.md`       |
| `skills/configure/references/personal.md`    | `docs/guide/configuration-keys/personal.md`       |
| `skills/configure/references/docs-sync.md`   | `docs/guide/configuration-keys/documentation.md`  |

Keeping the headings keeps every anchor, such as `#workstagesprompt`, so a
link changes only its path. Every rule `tests/test_configuration_text_home.py`
enforces still holds, aimed at the new folder:

- each of the 34 key paths has its own heading in exactly one file;
- each section's first line says `Shared:`, `Overridable:` or `Personal only:`;
- `personal.md` holds the table of every key, matching `tcw.config.PERSONAL_KEYS`.

**What leaves the moved files.** Where a moved file explains a concept the
topic guide already explains, the explanation goes and a link takes its
place: O1–O6 and O8–O14 in the Problem table. For each such pair, the topic
guide keeps the concept: why, how it fits, a short example. The key reference
keeps the exact rules: shape, values, default, who may set it, and the exact
error text. When one side has a fact the other lacks, the fact moves to the
side that owns it, so nothing is lost. For example,
`skills/configure/references/projects.md:66-69` gives a `parents[1].inherit`
error message that `multi-repo.md` does not. It stays in the key reference,
and `multi-repo.md` links to it.

**What stays in `skills/configure/`.** `SKILL.md` keeps its routing table
(`skills/configure/SKILL.md:25-32`), now pointing into
`docs/guide/configuration-keys/`, plus the agent procedure (R4) that sits in
the references today:

- `docs-sync.md:38-49`, setting the entries up with the user;
- `docs-sync.md:50-56`, creating tracked files that do not exist yet;
- `docs-sync.md:57-62`, deferred follow-up work becomes a work item;
- `docs-sync.md:63-`, common mistakes;
- `projects.md:221-`, after editing any of this;
- `stores.md:184-`, after changing a store's location.

Plan decides whether these stay as short files under
`skills/configure/references/` or move into `SKILL.md`.

**What else follows the move.** All of these name the files by path:
- the guides' links (`docs/guide/configuration.md:13-21`, `:115`, `:122`,
  `:299`, `:316`, `:360`, `:415`, `:522`, `:582`;
  `docs/guide/multi-repo.md:20-21`; `docs/guide/jira.md:168`, `:277`;
  `docs/guide/work.md:124`, `:221`; `README.md:398`);
- the documentation entry `skills/configure/references/<document>.md`
  (`.tcw/tcw-config.yaml:68-72`), and the line in `tests/test_repo_lifecycle.py:49`
  that pins it;
- `tests/test_shipped_text.py:42-59`, `:94-99`, `:176`;
- `tests/test_docs_describe_3_0.py:62-72`, `:80-100`;
- the per-document rows in `skills/README.md`, checked by
  `tests/test_dynamic_skill_marker.py`;
- eval case B11's check that the agent opened
  `configure/references/docs-sync.md` (`evals/evals.json:960`), and B12's
  check that it opened no `configure/references/` file (`evals/evals.json:1010`).

### 3. The command reference

`skills/work/references/commands.md` keeps:
- its goal-to-command table, cut to the command and, where it decides which
  command to run, the one option that does so (R1). For example, it keeps
  "`tcw work advance <slug> --force --reason`" for getting past a refusing
  gate. It drops the full option lists in `:10-30`;
- the agent advice "on exit 3 from `advance`, read standard error … do not
  reach for `--force`" (`:46-48`).

Its exit-code table (`:32-45`) and its section on addressing an item
(`:50-71`) become links to `docs/guide/cli.md` (R2). The quick-reference
tables in `skills/taxonomy/SKILL.md:222-240` and
`skills/capabilities/SKILL.md:217-` are cut the same way. Once only one copy
is left, `tests/test_exit_code_tables.py:12-14` drops `commands.md` from its
list. `tests/test_documented_cli_surface.py` keeps checking that every command
and option still named in a skill exists.

### 4. The other overlaps

- **O7, where a clone may be placed:** `docs/guide/multi-repo.md:516-578`
  owns it. `skills/configure/SKILL.md:48-56` and `skills/work/SKILL.md:148-166`
  keep what the agent should do on a refusal (report it, offer the two ways
  past it, do not retry), in one sentence, and link to the guide for the rules
  themselves. That removes D2.
- **O15, documentation entries:** `docs/guide/configuration.md:362-415` owns
  the concept, and `docs/guide/configuration-keys/documentation.md` owns the
  key. `skills/documentation-sync/SKILL.md` keeps only how to run the
  procedure.
- **O19, inheritance and overrides:** `docs/guide/taxonomy-and-capabilities.md:348-516`
  owns the rules. The two skills keep what an agent decides: when to write an
  override rather than change the parent, and what to report when a parent is
  not on this machine.
- **O20, installation:** `README.md:56-123` owns the install steps for people.
  `skills/setup/references/install.md` keeps its diagnosis procedure (checking
  who owns an existing `tcw` before replacing it, never `pip install` into a
  managed interpreter). It links to the README for the steps a person runs.
  D3 is fixed in the README.
- **O21, first Jira setup:** `docs/guide/jira.md` owns the facts.
  `skills/setup/references/jira.md` keeps its walk through the setup with the
  user, linking to the guide for each fact.

### 5. Guards against new copies

Three guards, each for a different failure:

1. **Every link is checked.** `link_problems` in
   `tests/test_docs_describe_3_0.py:200-231` already checks that each link in
   an "owned" document reaches a file and a heading. Today that set leaves out
   most skills and `docs/guide/web-viewer.md` (`:62-72`). The check covers
   instead every file under `skills/` and `agents/`, every file under
   `docs/guide/` (the new key reference included), and `README.md`. A link from
   a skill to a guide is written as a relative path, as the skills already do
   (for example `skills/configure/references/projects.md:17`). Installed copies
   of the plugin contain `docs/guide/`, so the path resolves there too (Use
   cases, S-2).
2. **A check that catches copies close to word for word.** A test compares
   each paragraph of more than 120 characters under `skills/` with those in
   `docs/guide/` and `README.md`, ignoring code blocks. It fails at a
   similarity of 0.9 or more, naming both places. A short list of allowed
   pairs, each with its reason, handles a deliberate exception. Today this
   check would fail on the three pairs named in the Problem. It cannot catch
   the same fact reworded, which is why rule 3 exists. It is cheap: on today's
   text, only the three pairs named in the Problem reach 0.9.
3. **The documentation entries say to link, not copy.** The
   `Skill-Driven-Component` entry (`.tcw/tcw-config.yaml:61-67`) is reworded:
   update the matching skill when what an agent must *do* changes, and link to
   `--help` or a guide for what a command or key *is*. The
   `Guide-Topic-Change` entry (`:40-48`) gains the key reference folder, and
   the `Configuration-Key-Change` entry points at it.

Rejected:
- **No guard.** Five disagreements (D1–D5) already exist between copies that
  nothing checked.
- **Generating skills from guides.** Skills and guides say different things
  to different readers. Generating one from the other would bring back the
  copying under another name.

### 6. Order relative to other work

- **TCW-192 blocks this item** (already recorded). It rewrites sample output
  inside `README.md` and `docs/guide/*.md`, and this item starts from those
  files. R6 makes the example projects the owner of sample output, so this
  item never brings hand-written output back.
- **TCW-195 should land first.** It writes the folder-to-category map and its
  coverage test. `docs/guide/configuration-keys/` then falls under the
  existing `docs/guide/**` rule (users, people, how to use TCW), so the map
  needs no new rule. If this item lands first, the new folder is still covered
  by that rule once TCW-195 lands.
- **TCW-41** fixes defects inside the same guides. Its edits are to sentences
  this item does not move, apart from the `configuration.md` tail it names
  (its item 1, under "Declaring which documents track which changes"). That
  section is O15. Whichever item lands second rebases onto the first. They do
  not block each other.
- **TCW-95** decides whether the documentation or the code for `inbox-query`
  changes. If it lands first, D1 is already fixed in one copy, and this item
  removes the other. If this item lands first, only one copy is left for
  TCW-95 to fix.
- **TCW-94** fixes the `<date>` mistake in
  `skills/documentation-sync/references/release-notes-and-changelogs.md`. D5
  is the same mistake in `commands.md`, so it is fixed here, and TCW-94 does
  not need to cover `commands.md`.

### 7. This is too large for one item

The work covers 21 overlaps across 14 skill documents and 8 guides, three
eval and test updates, and a guard. Plan should split it into child items
that can each be reviewed alone, in this order:

1. **The guards** (Design 5), with the allowed list holding today's three
   close copies. This makes every later child show its effect as allowed pairs
   removed and links still resolving.
2. **The configuration key reference** (Design 2, O1–O6, O8–O14), fixing D1
   and D4. This is the largest child.
3. **Command facts** (Design 3, O16–O18), fixing D5.
4. **The rest** (Design 4: O7, O15, O19, O20, O21), fixing D2 and D3.

Each child runs the evals named in AC-9 for the skills it touches.

## Abstraction litmus test

No new operation, and no operation changes. This item moves documentation and
changes tests and one configuration file's documentation entries. The backend
interface (`tcw/work/backend.py`) and every command are untouched.

## Use cases

- **UC-1 (a single project):** no cost. Nothing a project configures, runs or
  sees from the CLI changes. A person reading the docs finds every key in one
  place instead of two.
- **UC-2, UC-3, UC-4, UC-6 (related projects):** the guidance on parent links,
  manifests, stores and provisioning (O3–O9) is what moves. After the change,
  the facts each setup depends on are stated once, so D2-style gaps cannot
  open between copies.
- **UC-5 (a shared Jira project):** the Jira key reference moves (O11–O13),
  and D1, the one disagreement about which tickets are listed, is removed.
- **S-2 (which agent harness):** a skill that links to a guide works only if
  the guide is installed beside it. The installed plugin copies were checked
  on 2026-12-10: Claude Code (`~/.claude/plugins/cache/tcw/tcw/4.1.0/docs/guide`)
  and Codex (`~/.codex/plugins/cache/tcw/tcw/4.3.0/docs`) both contain
  `docs/`. Pi installs from a git clone of the whole repository (`README.md:96`)
  or from a local checkout (`README.md:100`). Its `package.json` declares only
  `skills` (`"pi": {"skills": ["./skills/*/SKILL.md"]}`), which loads the
  skills but does not limit which files are on disk. Pi was not installed on
  this machine, so the Pi case is an assumption (Risks, R2). An agent that
  reads only a stage prompt, without the skills, is not affected: stage
  prompts come from `tcw work stage prompt`, and this item changes no prompt
  text.
- **S-10 (things TCW does not own):** none. No file TCW reads or writes moves.

Checklist (`docs/use-cases.md:800-830`): 1–4 and 7–10 do not apply, because
no command, file format or key changes. 5: no assumption about who is present
changes. 6: answered under S-2 above.

## Acceptance criteria

- **AC-1.** Each overlap O1–O21 is resolved as Design 2–4 says. The owner
  holds the fact, and the other place holds a link, or one sentence and a link
  (Design 1). The reviewer checks this pair by pair against the Problem table.
- **AC-2.** D1–D5 are gone. For each one, the remaining copy says what the
  "Which is right" column says, and no other skill, guide or README states the
  fact differently. D1 counts as done if TCW-95 has already fixed it.
- **AC-3.** `docs/guide/configuration-keys/` holds the six files of Design 2.
  `tests/test_configuration_text_home.py`, aimed at that folder, passes:
  34 key paths, each with one heading in exactly one file, each with its
  label, and the `personal.md` table matching `PERSONAL_KEYS`. No file under
  `skills/configure/` has a heading naming a key path.
- **AC-4.** No skill file lists a command's options beyond the one that
  decides which command to run (R1). The reviewer checks
  `skills/work/references/commands.md`, `skills/taxonomy/SKILL.md` and
  `skills/capabilities/SKILL.md`. `tests/test_documented_cli_surface.py`
  passes.
- **AC-5.** The link check of Design 5.1 covers every Markdown file under
  `skills/`, `agents/` and `docs/guide/`, plus `README.md`, and passes. A test
  shows it failing when a skill links to a guide file that does not exist,
  and when it links to a heading that does not exist.
- **AC-6.** The near-copy check of Design 5.2 passes with an empty allowed
  list. A test shows it failing on a skill paragraph copied from a guide.
- **AC-7.** The `Skill-Driven-Component`, `Guide-Topic-Change` and
  `Configuration-Key-Change` entries in `.tcw/tcw-config.yaml` say what
  Design 5.3 says. `tcw validate` passes, and `tcw work docs` prints them.
- **AC-8.** Every test that named a moved or emptied file names its new place:
  `test_shipped_text.py`, `test_docs_describe_3_0.py`, `test_repo_lifecycle.py`,
  `test_exit_code_tables.py` and `test_dynamic_skill_marker.py`, with the rows
  in `skills/README.md`. The whole suite passes when run as CI runs it (bare
  `pytest`).
- **AC-9.** Eval cases B11 (configure) and B12 (setup), with their path checks
  updated to the new files, are run in both arms before and after the change.
  The with-skill arm passes at least the assertions it passed before. Cases
  B1, B2, B9 (work), B3 (capabilities) and B4 (taxonomy) are run the same way
  for the skills Design 3 and 4 shorten. The before and after results are
  recorded in the implement round. These runs cost money, so the item says so
  before running them.
- **AC-10.** No sample `tcw` output in `README.md` or `docs/guide/` was
  written by this item (R6). The diff adds no fenced output block that TCW-193
  does not check.

### Coverage

The axes are the ownership rules R1–R6 (Design 1) and the guards G1–G3
(Design 5).

| AC    | R1                      | R2                 | R3                 | R4                 | R5                    | R6                                                   | G1 links     | G2 near-copy | G3 entries    |
| ----- | ----------------------- | ------------------ | ------------------ | ------------------ | --------------------- | ---------------------------------------------------- | ------------ | ------------ | ------------- |
| AC-1  | O17                     | O16, O18           | O1–O15, O19, O21   | O7, O15, O19, O21  | O20                   | n/a: no overlap is sample output (Problem table)     | —            | —            | —             |
| AC-2  | —                       | D5                 | D1, D2, D4         | —                  | D3                    | n/a: no D concerns sample output                     | —            | —            | —             |
| AC-3  | —                       | —                  | key reference test | —                  | —                     | —                                                    | —            | —            | —             |
| AC-4  | review + `test_documented_cli_surface.py` | —     | —                  | —                  | —                     | —                                                    | —            | —            | —             |
| AC-5  | —                       | —                  | —                  | —                  | —                     | —                                                    | link test    | —            | —             |
| AC-6  | —                       | —                  | —                  | —                  | —                     | —                                                    | —            | near-copy test | —           |
| AC-7  | —                       | —                  | —                  | —                  | —                     | —                                                    | —            | —            | `tcw validate`, `tcw work docs` |
| AC-8  | —                       | `test_exit_code_tables.py` | `test_shipped_text.py`, `test_docs_describe_3_0.py` | — | —            | —                                                    | —            | —            | `test_repo_lifecycle.py` |
| AC-9  | evals B1–B4, B9         | —                  | eval B11           | evals B11, B12     | eval B12              | —                                                    | —            | —            | —             |
| AC-10 | —                       | —                  | —                  | —                  | —                     | review of the diff                                   | —            | —            | —             |

A dash means that criterion has nothing to say about that rule. R4 has no
test of its own: whether a sentence is agent procedure is a judgment, so
AC-1's review and AC-9's evals are what check it.

## Risks

- **R1. Removing text can drop something an agent relied on.** A sentence that
  looked like a copied fact may have been what steered an agent. Mitigation:
  AC-9's before-and-after evals. Only B11 and B12 exercise `configure` and
  `setup`, so most of the configuration key reference is not measured by any
  eval. The children should keep "one sentence and a link" wherever an agent
  must act on the fact immediately.
- **R2. Pi, assumed rather than checked.** If a Pi install carried only the
  files `package.json` names, every link from a skill to a guide would be
  broken under Pi. The README says Pi installs from a git clone, which brings
  the whole repository, but this was not checked on a real Pi install. Check
  it at plan, before the key reference leaves `skills/`.
- **R3. Reversing TCW-75.** Design 2 undoes a decision made deliberately and
  backed by a test. If the user does not confirm the reversal (Notes,
  question 1), Design 2 is replaced by the alternative there, and the rest of
  the spec still holds.
- **R4. The overlap list may be incomplete.** It came from a paragraph
  similarity scan plus reading section by section. A fact restated in a
  single sentence can be missed. The guards catch only close copies, so a
  missed reworded fact survives until someone notices it.
- **R5. Links into guides make skills longer to use.** An agent has to open a
  second file to get a fact it used to have in front of it. This costs
  reading, not correctness, and R1's "one sentence and a link" limits it.
- **R6. Collisions with TCW-41, TCW-95 and TCW-192.** All three edit the same
  files. Design 6 sets the order, and TCW-192 is recorded as a blocker.

## Notes

### Open questions for the user

1. **Confirm the reversal of TCW-75** (Design 2). The alternative: keep
   `skills/configure/references/` as the one home of the key reference, which
   it already is, and still apply everything else here (O7 and O15–O21, all
   five disagreement fixes, and all three guards). Then only the concept
   copies inside those six files are removed, by linking to the guides. The
   alternative costs less: no move, no link rewrites, no eval path changes.
   The cost is an exception in TCW-195's folder map, because those six files
   would be read by people and agents alike while sitting under `skills/`,
   which the map labels as for agents. The spec follows the request. The
   alternative is the smaller change.
2. **Folder name.** `docs/guide/configuration-keys/` was picked to sit apart
   from the existing `docs/guide/configuration.md`. Another name is fine. The
   only cost is the link rewrites in Design 2.

### How the overlap scan was run

A throwaway script compared every paragraph of more than 120 characters
(code blocks removed, table rows skipped) in `skills/**/*.md` against those in
`docs/guide/*.md` and `README.md`, using Python's `difflib.SequenceMatcher`.
It printed each skill paragraph's best match at 0.55 or more. Thirteen
paragraphs matched. Three rated 0.90 or more. The table in the Problem section
was then built by reading each skill reference against the guide sections
that its headings name.

### What was run against today's code

- `tests/test_configuration_text_home.py`, `tests/test_exit_code_tables.py`
  and `tests/test_documented_cli_surface.py` pass (607 tests). They are the
  starting point for AC-3, AC-4 and AC-8.
- The link tests in `tests/test_docs_describe_3_0.py` pass. Running
  `link_problems` over the wider set of AC-5 (43 files: every Markdown file
  under `skills/`, `agents/` and `docs/guide/`, plus `README.md`) found no
  problems, so widening the check needs no fixes today.
- The near-copy scan of Design 5.2, at 0.9, finds exactly the three pairs
  named in the Problem.
