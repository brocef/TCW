# Spec — Recommend .tcw/prompts/ and .tcw/hooks/ to TCW users for their own prompt files and hook scripts

## Capability changes

Changed, no new or removed capability:

- `tcw.capabilities/work/configure-the-work-lifecycle` gains one sentence:
  the recommended place for the files its bindings name (`.tcw/prompts/`) and
  the scripts they run (`.tcw/hooks/`), as advice, not a rule.
- `tcw.capabilities/work/configure-procedures` changes its example's path,
  `docs/procedures/unattended-work.md`
  (`docs/capabilities/work/configure-procedures/description.md:9`), to
  `.tcw/prompts/procedures/unattended-work.md`.

No taxonomy term changes. No other record names a location for a project's
own prompt files or scripts: a search of `docs/capabilities/` and
`docs/taxonomy/` for `docs/<folder>/<file>.md`, `scripts/` and `bin/` paths
finds only the line above.

## Problem

TCW never says where a project should keep the files its configuration binds
to stages and procedures, or the scripts its hooks run. Its examples scatter
them across ordinary project folders:

- `docs/guide/configuration.md:282` binds `file: docs/lifecycle/spec-for-bugs.md`,
  `:284` binds `generate: ./bin/spec-notes.sh`, and `:290` runs
  `sh scripts/notify-team.sh`.
- The git example tells users to copy the commit hook "into your own
  repository, for example as `scripts/tcw-commit-item.sh`"
  (`docs/guide/configuration.md:426-430`), and its configuration runs
  `sh scripts/tcw-commit-item.sh` (`:502`, `:534`, `:579`).
- The `configure` skill's examples use `scripts/notify-team.sh`
  (`skills/configure/references/work.md:163`),
  `docs/lifecycle/planning-rules.md` (`:203`, explained at `:239-241`),
  `docs/lifecycle/spec-bug.md` (`:257`) and `docs/procedures/search.md` (`:441`).
- The capability record above uses `docs/procedures/unattended-work.md`.

A team that follows them ends up as this repository did: files that change
how agents work sit among documentation only people read, and nothing tells a
reader which is which (TCW-194, its parent). TCW already has one folder that
holds what it reads for a project, `.tcw/`, but the guide's list of what that
folder holds names only TCW's own files (`docs/guide/configuration.md:29-46`).

## Goals

1. Recommend, in TCW's guide and in the `configure` skill, `.tcw/prompts/`
   for text files bound with `file:` and `.tcw/hooks/` for the scripts TCW
   runs (`command:` in `pre` and `post` lists, and `generate:` scripts).
2. Make every example of a binding in those documents follow the advice.
3. Say why the advice works, and where it stops: personal files, and projects
   in a family.
4. Tell an agent applying the advice to put new files there, and to leave
   existing files where they are unless the user asks to move them.
5. Tell users of the next release, in its release notes.

## Non-goals

- **No requirement.** A project whose prompt files sit under `docs/` keeps
  working unchanged; nothing warns about it.
- **No code change.** `tcw project new` does not create `.tcw/prompts/` or
  `.tcw/hooks/` (git does not record an empty folder, so the folders would
  vanish from every clone), no command's output or `--help` changes, and
  `tcw validate` gains no check.
- **No migration step.** `tcw migrate` does not move anyone's files.
- **This repository's own files** move in TCW-195, not here. The example
  projects under `examples/` are the exception: they show users what the
  advice looks like, so this item moves their files (Design 5a).
- **One owner per fact** between guides and skills is TCW-197. This item
  changes the text both currently hold; it does not decide which keeps it.
- **Where TCW's built-in text lives** (`tcw/work/prompts/`,
  `tcw/work/procedures/`) is unchanged; users never edit it.
- **TCW never uses the two names itself.** Once users are told to keep their
  own files in `.tcw/prompts/` and `.tcw/hooks/`, TCW gives up those names:
  no later release creates, reads or lists anything under them on its own,
  only what a project's configuration names. TCW does add files to `.tcw/`
  over time (the migration progress and record files did), so this is the one
  part of the item that is hard to undo. *Decided by the user, 2026-12-10:*
  where a project keeps its prompts and hooks is up to its maintainer; TCW's
  own repository uses `.tcw/` and encourages others to, and never requires it.

## Design

### 1. The advice

The guide's section "The `.tcw/` folder" (`docs/guide/configuration.md:29-46`)
lists what TCW itself keeps there. After that list it gains a short part,
"Your own files in `.tcw/`", saying:

- `.tcw/prompts/` is the recommended place for the text files your
  configuration binds with `file:`: extra stage instructions, procedure text,
  templates. The guide suggests, without requiring it, `.tcw/prompts/lifecycle/`
  for text bound to stages (with `lifecycle/templates/` for outlines) and
  `.tcw/prompts/procedures/` for procedure text. It is the layout TCW's own
  example project `examples/unary/bookshelf` uses once this item moves its
  files (Design 5a), and the layout TCW's own repository uses after TCW-195;
  until TCW-195 lands, the guide does not claim the latter. *Decided by the
  user, 2026-12-10: the guide suggests these subfolders, as a suggestion and
  not a rule.*
- `.tcw/hooks/` is the recommended place for the scripts TCW runs for you: the
  commands in a stage's `pre` and `post` lists, and `generate:` scripts. TCW
  treats a `generate:` script as a hook already: it receives the
  `TCW_HOOK_ROLE`, `TCW_HOOK_KIND`, `TCW_HOOK_ID` and `TCW_HOOK_PHASE`
  variables (`docs/guide/configuration.md:344-346`), and `work.hooks` limits
  apply to it. *Decided by the user, 2026-12-10: `generate:` scripts are
  included.*
- Keeping them there shows a reader that changing them changes how TCW and the
  agents working in the project behave, and keeps them apart from
  documentation that only people read.
- It is a recommendation. A `file:` may name any file inside the project's
  folder, and a command may run anything, inside the project or not
  (`_confinement`, `tcw/config.py:817-848`, checks only `file`).
- **Who `.tcw/` is for** (the user's framing, 2026-12-10, used in the guide
  text): a project's `.tcw/` folder is for the people developing that project
  and the projects related to it (its parents, siblings and children), not for
  people who install TCW and use it as a tool. So it is the natural home for
  the files that shape how that project is developed.
- Where to keep these files is the project maintainer's choice; the guide
  encourages `.tcw/` and never requires it.
- TCW itself never creates or reads anything under these two names, only the
  files a project's configuration names; they are yours (Non-goals; decided).

### 2. Why it works (said in the guide, in a sentence each)

- **They are committed by default.** The `.tcw/.gitignore` that TCW writes
  ignores only its personal files and, for a project that came through
  `tcw migrate`, the migration progress file: `tcw project new` writes
  `/tcw-config.local.yaml` and `/tcw-manifest.local.yaml`
  (`tcw/store/fs.py:225-228`, written by `ignore_personal_files` at
  `:252-269`, called from `tcw/cli.py:97`), and `tcw migrate` adds the
  progress record's rule (`tcw/migrate/config.py:353-375`). The leading `/`
  limits each rule to that one file.
- **The paths are short.** A `file:` in `.tcw/tcw-config.yaml` is read from
  the project's root, not from `.tcw/` (`tcw/config.py:100-111`), so it is
  written `file: .tcw/prompts/…`; and it must stay inside the project, which
  `.tcw/` is (`tcw/config.py:817-848`, `tcw/work/resolve.py:106-125`).
- **Scripts run from the project's root** (`tcw/work/hooks.py:79`,
  `tcw/work/generate.py:224`), so `command: sh .tcw/hooks/notify-team.sh`
  works as written.
- **Nothing in TCW objects to extra files there.** `tcw validate` scans only
  the store folders (`tcw/validate.py:172-179`), and no code lists the
  contents of `.tcw/`: the search for projects skips the folder
  (`tcw/store/project.py:2459`), as does `tcw/migrate/family.py:233`.

### 3. Personal files

`.tcw/prompts/` and `.tcw/hooks/` are for the team's files, which are
committed. A `file:` in a person's `.tcw/tcw-config.local.yaml` is also read
from the project's root (`tcw/config.py:108-109`), so a personal prompt file
put in `.tcw/prompts/` would be committed unless ignored. The full text goes in
the guide's personal-configuration part ("Keeping it to yourself",
`docs/guide/configuration.md:561-583`, and the layers section it links to);
the personal-configuration reference
(`skills/configure/references/personal.md`) gets one sentence and a link to it
(TCW-197's rule that a skill may keep one sentence and a link). It says:

- keep a personal file out of those two folders. If it must sit inside the
  project, list it in `.git/info/exclude`, which is never committed and is
  shared by every linked worktree of the repository, rather than in
  `.tcw/.gitignore`, which would commit the person's file name into the
  team's file;
- a personal hook's script is best kept outside the project altogether: a
  command is not confined to the project (Design 1), so
  `command: sh ~/bin/tcw-commit-item.sh` works from every checkout and
  worktree and is never committed. The guide's personal example at
  `docs/guide/configuration.md:579` becomes exactly that, with one sentence
  saying why;
- a linked git worktree with no personal file of its own uses the main
  checkout's, but reads its `file:` paths and runs its commands from the
  worktree (`docs/capabilities/cli/override-the-team-configuration-for-myself/description.md:13`),
  so an untracked file must exist in the worktree too;
- a `file:` in the user-wide file is read from that file's own folder
  (`tcw/config.py:110-111`), which is the place for a person's text that
  applies to every project.

### 4. Projects in a family

Stage and procedure bindings are each project's own: a parent passes down only
`work.tags` and `work.jira` (`tcw/config.py:69`, `_inherited_part` at
`:1127-1135`). The guide already says so in "What a project takes from its
parents" (`docs/guide/configuration.md:126-145`, at `:141-145`); the new part
links there rather than restating it. What it adds:

- in a monorepo (UC-3) each project keeps its own `.tcw/prompts/` and
  `.tcw/hooks/`;
- a child's `file:` cannot name a file in its parent's folder, because a
  `file:` must stay inside its own project (Design 2), and a symlink inside
  the child pointing at the parent's file is refused too, because the check
  follows symlinks (`tcw/config.py:831-832`, `tcw/work/resolve.py:118-119`);
- text shared by several projects is either copied, or printed by a
  `generate:` script that reads the shared file (scripts are not confined:
  they run from the project's root and may use a relative path such as
  `../../.tcw/prompts/shared.md`).

This is what TCW does today, not a change. It is also a known gap of UC-3,
which this item records in `docs/use-cases.md` (UC-3's "Known gaps", now
"none recorded" at `:272`): stage and procedure text cannot be shared within
a family except by copying it or by a `generate:` script. That file's
documentation entry asks for known gaps to be recorded there.

### 5. The examples

Every binding example that names a file or script in the documents TCW ships
to users follows the advice:

| Where | Now | Becomes |
| --- | --- | --- |
| `docs/guide/configuration.md:282` | `docs/lifecycle/spec-for-bugs.md` | `.tcw/prompts/lifecycle/spec-for-bugs.md` |
| `docs/guide/configuration.md:284` | `./bin/spec-notes.sh` | `.tcw/hooks/spec-notes.sh` |
| `docs/guide/configuration.md:290` | `scripts/notify-team.sh` | `.tcw/hooks/notify-team.sh` |
| `docs/guide/configuration.md:502, 534` | `scripts/tcw-commit-item.sh` | `.tcw/hooks/commit-item-after-move.sh` |
| `docs/guide/configuration.md:579` (personal) | `scripts/tcw-commit-item.sh` | `~/bin/tcw-commit-item.sh` (Design 3) |
| work-lifecycle key reference `:163` | `scripts/notify-team.sh` | `.tcw/hooks/notify-team.sh` |
| work-lifecycle key reference `:203, 239-241` | `docs/lifecycle/planning-rules.md` | `.tcw/prompts/lifecycle/planning-rules.md` |
| work-lifecycle key reference `:257` | `docs/lifecycle/spec-bug.md` | `.tcw/prompts/lifecycle/spec-bug.md` |
| work-lifecycle key reference `:441` | `docs/procedures/search.md` | `.tcw/prompts/procedures/search.md` |
| `configure-procedures/description.md:9` | `docs/procedures/unattended-work.md` | `.tcw/prompts/procedures/unattended-work.md` |

`command: test -f docs/plan-approved` (`docs/guide/configuration.md:287`,
`skills/configure/references/work.md:160`) stays: it checks a project
document, it does not run a script.

The "work-lifecycle key reference" is `skills/configure/references/work.md`,
and the "personal-configuration reference" is
`skills/configure/references/personal.md`. Both stay where they are: the user
decided on 2026-12-10 that the configuration-key reference stays in
`skills/configure/references/` (TCW-75). Line numbers are today's.

The paragraph at `skills/configure/references/work.md:237-240`, which explains
that a `file:` path is read from the project's root, keeps its point with the
new path, and moves below the "Binding kinds" table: today it sits between
the table's `file` row and its `generate` row, so the `generate`, `skill` and
`command` rows render as stray text with no header.

The stage examples show the suggested `lifecycle/` subfolder and the
procedure example the `procedures/` subfolder (Design 1).

### 5a. TCW's own example project follows the advice

TCW-191's example projects already keep their hook scripts in
`.tcw/hooks/` and their `file:` prompt files in `.tcw/prompts/`, but not in
the layout Design 1 recommends. Only `examples/unary/bookshelf` binds prompt
files or scripts (no other example's configuration holds a `file:` or
`generate:` binding), and it differs in two ways:

- its prompt files sit directly in `.tcw/prompts/` (`spec.md`,
  `implement.md`, and the procedure text `create-work.md`), not in
  `lifecycle/` and `procedures/`;
- its `generate:` script is in the prompts folder:
  `examples/unary/bookshelf/.tcw/tcw-config.yaml:40` runs
  `generate: sh .tcw/prompts/plan-context.sh`, where Design 1 recommends
  `.tcw/hooks/`.

TCW-191's spec says the examples follow whatever folders this item settles
on (`docs/work/TCW-191-…/spec/spec.md:257-266`, "Where the files live"), so
this item moves them. A user reading the guide's advice and then the
example would otherwise see two layouts.

| Now (under `examples/unary/bookshelf/`) | Becomes |
| --- | --- |
| `.tcw/prompts/spec.md` | `.tcw/prompts/lifecycle/spec.md` |
| `.tcw/prompts/implement.md` | `.tcw/prompts/lifecycle/implement.md` |
| `.tcw/prompts/create-work.md` | `.tcw/prompts/procedures/create-work.md` |
| `.tcw/prompts/plan-context.sh` | `.tcw/hooks/plan-context.sh` |

The files move with `git mv`, so their history follows. Everything that
names them follows too:

- `examples/unary/bookshelf/.tcw/tcw-config.yaml`: the `file:` bindings at
  `:28`, `:46` and `:67`, and the `generate:` binding at `:40`, which becomes
  `generate: sh .tcw/hooks/plan-context.sh`.
- `plan-context.sh` itself: today it lists `"$TCW_CONFIG_DIR"/.tcw/prompts/*.md`,
  which finds nothing once the files are in subfolders. It lists
  `"$TCW_CONFIG_DIR"/.tcw/prompts/*/*.md` instead, printing each path from
  `.tcw/prompts/` (`lifecycle/implement.md`), so its output is
  `Prompt files in .tcw/prompts: lifecycle/implement.md lifecycle/spec.md procedures/create-work.md`.
  Its comment changes to match.
- `examples/unary/README.md` rows 5 (`:108-113`), 7 (`:152`) and 8
  (`:163`) name the new paths, and its folder tree (`:13-14`) shows
  `prompts/lifecycle/` and `prompts/procedures/`, with `hooks/` described as
  the scripts TCW runs, the `generate:` script among them.
- `tests/test_examples.py`: `test_05_stage_prompt_bindings` (`:344`, the
  script's expected output at `:349-350`, and `:358`),
  `test_07_procedure_extended` (`:397`) and the comment at `:414` name the
  new paths.
- `tests/test_examples.py:186-206`, `test_prompt_files_under_prompts`, is
  tightened: today a `command:` or `generate:` binding may run a script under
  either `.tcw/hooks/` or `.tcw/prompts/`; after this item it must run one
  under `.tcw/hooks/`. Its docstring and name say so
  (`test_prompt_files_and_scripts_where_the_guide_recommends`).

TCW-191's upcoming changelog file
(`docs/changelogs/upcoming/TCW-191-…md:26`) says "prompt files live under
`.tcw/prompts/`", which stays true; it is another item's file and is not
edited. This item's own changelog entry records the move (Design 8).

### 6. The commit hook example

The guide's git example (`docs/guide/configuration.md:417-540`) tells the
reader to copy TCW's script into their repository as
`.tcw/hooks/commit-item-after-move.sh` (the same name and folder TCW's own
repository uses if TCW-195 moves its copy, which TCW-195 confirms with the
user at implement), and every `post:` entry in the example's team
configuration runs `sh .tcw/hooks/commit-item-after-move.sh`. The personal
example at `:579` is the exception of Design 3. The link to TCW's copy points to
wherever that file is when this item is implemented:
`docs/guide/examples/commit-item-after-move.sh` before TCW-195,
`.tcw/hooks/commit-item-after-move.sh` after it (TCW-195 updates every path
pointing at the files it moves). `tests/test_git_example.py:206-262` compares
the script's text with the guide's `sh` block and loads the guide's `yaml`
block; neither depends on the folder the command names, so it keeps passing.

### 6a. What the `configure` skill tells an agent

`skills/configure/SKILL.md` (`:13-80`) gains one sentence, after its table of
references: when a change needs a new prompt file or hook script, put it in
`.tcw/prompts/` or `.tcw/hooks/`; keep existing bound files where they are
unless the user asks to move them. Without it an agent applying the advice
could move a project's working files unasked. The rest of the advice is in
the guide, linked from the work-lifecycle key reference.

### 7. Where nothing changes

- `README.md` says nothing about where to keep these files today (its only
  `.tcw/` mentions are the manifest and `tcw-config.yaml`, `README.md:223, 263`).
  Its row for the configuration guide (`README.md:392`) gains "where to keep
  your own prompt files and hook scripts".
- The `setup` skill and every other skill except `configure`, TCW's built-in stage and procedure
  text, and every command's `--help` suggest no location (searched: no
  `file:`, `command:` or `generate:` example outside
  `docs/guide/configuration.md`, `docs/guide/linking-and-validation.md:350`,
  which is about a different file, and `skills/configure/references/`).

### 8. Release notes and changelog

- `docs/release-notes/upcoming/TCW-196-recommend-tcw-prompts-and-tcw-hooks-to-tcw-users-for-their-own-prompt-files-and-hook-scripts.md`,
  under `## Improvements`: TCW now recommends `.tcw/prompts/` and
  `.tcw/hooks/`; nothing needs changing in an existing project.
- `docs/changelogs/upcoming/` file of the same name, under `## Changed`: the
  guide's `.tcw/` section, the binding examples, the two capability
  records, the `configure` skill's sentence, and the repaired "Binding kinds"
  table; and, under `## Internal`, the example project's moved files and the
  tightened `test_prompt_files_under_prompts`.
- The documentation entries this item fires, from `tcw work docs`:
  `docs/guide/<topic>.md` (Guide-Topic-Change: the configuration guide),
  `README.md` (Public-API: the guide-table row, Design 7), the two upcoming
  files above (Public-API, Any-Code-Change),
  `skills/configure/references/<document>.md` (the binding examples; no key
  changes, so Configuration-Key-Change does not strictly fire, but these files
  are edited), `docs/use-cases.md` (Project-Setup-Change: the UC-3 known gap,
  Design 4), and **`examples/<setup>/README.md`** (Public-API:
  `examples/unary/README.md` names the moved files, Design 5a; the index in
  `examples/README.md` names no prompt file and is unchanged). `docs/guide/jira.md`
  and `skills/<component>/SKILL.md` do not fire: no Jira behavior and no
  component's command changes; `skills/configure/SKILL.md` is edited for
  Design 6a.

### 9. Order with TCW-195 and TCW-191

This item edits no file TCW-195 moves, so either may land first; Design 6 is
the one place the meaning depends on the order, and it says what to do in
each. Both items edit `docs/guide/configuration.md` (TCW-195 changes the link
at `:427`) and TCW-195 restructures `README.md`, whose guide-table row this
item edits; whichever lands second rebases. TCW-197 edits paragraphs in
the same reference files in place and moves none of them.
TCW-191's example projects use the same two folder names, but not yet the
suggested subfolders, and one keeps a `generate:` script in the prompts
folder; this item brings them into line (Design 5a). TCW-191 is completed,
so nothing there is waiting on this. If the folder names ever change again,
the examples follow.

## Abstraction litmus test

No new operation, and no operation changes. Where a project keeps the files
its configuration names is a fact the repository owns, identical with either
backend.

## Use cases

- **UC-1 a single project:** the advice as written. Costs nothing: it is
  optional and creates nothing.
- **UC-2 a library others read** and **UC-7 a public library:** stage and
  procedure bindings do not cross parent links (Design 4), so a library's
  prompt files serve only the library; the advice is unchanged.
- **UC-3 a monorepo:** each project keeps its own `.tcw/prompts/` and
  `.tcw/hooks/`; sharing text needs a copy or a `generate:` script (Design 4),
  recorded as a known gap of UC-3.
- **UC-4 many repositories and a planning workspace:** the prompt files live
  with the project whose configuration binds them, not with its work store,
  which may be in another repository; a `file:` cannot point into that other
  repository (Design 2).
- **UC-5 shared Jira project, UC-6 a project not on this machine, UC-8
  separate families:** untouched; no binding crosses projects.
- **S-2 harness:** documentation and skill text only, read the same way by
  Claude Code, Codex and Pi.
- **S-4 worktrees and S-5 personal configuration:** Design 3
  (`.git/info/exclude` is shared by linked worktrees; a personal hook script
  outside the project is found from every worktree).
- **S-9 versions:** paths in `file:` and `command:` were always free-form, so
  every TCW 4.x reads the recommended layout.
- **S-11 version control:** "committed by default" holds where `tcw project new`
  wrote the ignore rules; with no git, it writes none and says so (`tcw/cli.py`,
  S-11), and the advice still holds without that sentence.

Checklist: 1 (where it looks) — `file:` paths from the project root, Design 2;
2 (whose things) — none; 3 (across projects) — bindings do not cross, Design 4;
4 (backends) — same in both; 5 (who) — no person assumed; 6 (harness) — S-2;
7 (halfway) — nothing to stop; 8 (single project) — no cost; 9 (versions) —
no format change; 10 (testing the setup claimed) — criterion 9 below runs the
advice in a parent and child linked by `parents:`, not only a single project.

## Acceptance criteria

1. `docs/guide/configuration.md`, section "The `.tcw/` folder", recommends
   `.tcw/prompts/` for files bound with `file:` and `.tcw/hooks/` for
   `command:` and `generate:` scripts, says it is a recommendation, says
   `tcw project new` does not create the folders, says a `file:` must stay
   inside the project while a command may run anything, says TCW never
   uses the two names itself, suggests (as a suggestion) the
   `.tcw/prompts/lifecycle/` and `.tcw/prompts/procedures/` subfolders, and
   says a project's `.tcw/` folder is for the people developing that project
   and its related projects, not for people who only install and use TCW, and
   that where to keep these files is the maintainer's choice.
2. The same part says, one sentence each, the four facts of Design 2:
   committed by default, `file:` read from the project root, scripts run from
   the project root, nothing in TCW objects to the folders.
3. The following check passes: every named file exists, and the `grep` exits
   with code 1 (no match). A missing file makes it fail (`test -f` fails, or
   `grep` exits 2), so it cannot pass by checking nothing. `<key-refs>` is
   `skills/configure/references/work.md skills/configure/references/personal.md`.
   ```sh
   files="docs/guide/configuration.md <key-refs> docs/capabilities/work/configure-procedures/description.md"
   for f in $files; do test -f "$f" || { echo "missing $f"; exit 1; }; done
   grep -nE "(file|generate): (\./)?(docs|scripts|bin)/|command: sh (\./)?(scripts|bin|docs)/" $files
   test $? -eq 1
   ```
   Every row of the Design 5 table shows its "Becomes" value.
4. The guide's git example names `.tcw/hooks/commit-item-after-move.sh` as the
   copy's place; every `post:` command in the example's team configuration
   blocks (`.tcw/tcw-config.yaml`) runs `sh .tcw/hooks/commit-item-after-move.sh`;
   the personal block under "Keeping it to yourself" (`.tcw/tcw-config.local.yaml`)
   runs `sh ~/bin/tcw-commit-item.sh` and says in one sentence why it lives
   outside the project; and the link to TCW's copy resolves to an existing file.
5. The guide's personal-configuration text says the three points of Design 3
   (`.git/info/exclude` named before `.tcw/.gitignore`), and the
   personal-configuration key reference holds one sentence on them with a
   link to that text, not a copy.
6. `docs/guide/configuration.md`'s new part links to "What a project takes
   from its parents" rather than restating it, and says the Design 4
   additions: each project keeps its own folders, a `file:` or a symlink
   cannot reach a parent's folder, and how to share text.
7. `docs/capabilities/work/configure-the-work-lifecycle/description.md` names
   the two folders as recommended, and `configure-procedures/description.md:9`
   reads `.tcw/prompts/procedures/unattended-work.md`; `tcw validate` exits 0.
8. The release-notes and changelog entry files of Design 8 exist, under the
   headings named there, and `README.md`'s configuration-guide row mentions
   where to keep your own prompt files and hook scripts.
9. A new test beside `tests/test_git_example.py` builds, in `tmp_path` inside
   a `git init`ed folder, a parent project and a child project in a subfolder
   whose `.tcw/tcw-config.yaml` lists the parent in `parents:` with `config`
   among what it inherits (the default `all`). Each binds its own
   `.tcw/prompts/x.md` (distinct text) with `file:` on a stage and its own
   `.tcw/hooks/x.sh` (writing a distinct marker file) as a `post` command. It
   checks:
   - the child's `tcw work stage prompt` contains the child's text and **not**
     the parent's, and the parent's contains its own;
   - `tcw work advance` of a child item runs the child's hook and **not** the
     parent's (the parent's marker file is absent);
   - a child `file: ../.tcw/prompts/x.md`, and a symlink inside the child
     pointing at the parent's file, are each reported as resolving outside
     the child;
   - `tcw validate` exits 0 in both projects with the folders present;
   - `git check-ignore .tcw/prompts/x.md .tcw/hooks/x.sh`, after the project's
     `.tcw/.gitignore` is written as `tcw project new` writes it, prints
     nothing and exits 1.
10. `skills/configure/SKILL.md` holds the Design 6a sentence: new files go in
    the two folders, existing ones stay unless the user asks.
11. In the work-lifecycle key reference, the "Binding kinds" table is one
    unbroken table (its `generate`, `skill` and `command` rows follow the
    `file` row directly), and the paragraph about `file:` paths sits below it.
12. `docs/use-cases.md` UC-3's "Known gaps" records that stage and procedure
    text cannot be shared within a family except by copying or a `generate:`
    script.
13. No file under `tcw/` changes, and the full suite passes when run as CI
    runs it (bare `pytest`).
14. `examples/unary/bookshelf` keeps its stage prompt files in
    `.tcw/prompts/lifecycle/`, its procedure text in `.tcw/prompts/procedures/`
    and its `generate:` script in `.tcw/hooks/`, as Design 5a's table says,
    with `.tcw/prompts/` holding no file directly; `examples/unary/README.md`
    names the new paths and no old one; and `test_prompt_files_under_prompts`
    (renamed as Design 5a says) fails for a `command:` or `generate:` binding
    that runs a script under `.tcw/prompts/`, which is checked by pointing the
    bookshelf's `generate:` back at `.tcw/prompts/plan-context.sh` once, seeing
    the test fail, and restoring it. `tests/test_examples.py` passes, including
    `test_05_stage_prompt_bindings` with the script's new output.

### Coverage

| Criterion | D1 advice | D2 why | D3 personal | D4 family | D5 examples | D6 hook | D6a agent | D7 unchanged | D8 notes | D9 order |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | review of guide text | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 2 | n/a | review of guide text; test 9 runs all four claims | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 3 | n/a | n/a | n/a | n/a | the check | n/a: the grep excludes `command: test -f`, Design 5 | n/a | n/a | n/a | key references named directly, Design 5 |
| 4 | n/a | n/a | personal block | n/a | n/a | `test_git_example.py` (first `yaml` block only, `:220-224`) + link check | n/a | n/a | n/a | D9: link target chosen at implement |
| 5 | n/a | n/a | review of both texts | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 6 | n/a | n/a | n/a | review; test 9 | n/a | n/a | n/a | n/a | n/a | n/a |
| 7 | n/a | n/a | n/a | n/a | capability record | n/a | n/a | n/a | n/a | n/a |
| 8 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | README row | entry files | n/a |
| 9 | n/a | new test | n/a | new test | n/a | n/a | n/a | n/a | n/a | n/a |
| 10 | n/a | n/a | n/a | n/a | n/a | n/a | review of skill | n/a | n/a | n/a |
| 11 | n/a | n/a | n/a | n/a | table renders | n/a | n/a | n/a | n/a | n/a |
| 12 | n/a | n/a | n/a | known gap recorded | n/a | n/a | n/a | n/a | n/a | n/a |
| 13 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | `git diff --stat -- tcw/` empty | n/a | n/a |
| 14 | n/a | n/a | n/a | n/a | D5a: `tests/test_examples.py`, the tightened test, and a one-time failing check | n/a | n/a | n/a | n/a | D9: examples brought into line |

## Risks

- **TCW-197 edits the same reference files in place.** It moves none of
  them (the user's decision). Criteria 3 and 5 still fail when a named file is
  missing, so a later move could not make them pass by checking nothing. The
  full advice sits in the guide only, with one sentence and a link in the
  skill, so TCW-197 has nothing to remove.
- **A reader takes the advice as a requirement** and moves working files for
  nothing. The guide says plainly that existing locations keep working.
- **Hidden folder.** Files starting with a dot are easy to miss in a file
  browser; the guide's `.tcw/` section is where a reader looks for them, and
  that is where the advice goes.
- **TCW gives up two names inside its own folder** (Non-goals). The one part
  that is hard to undo; the user confirmed it on 2026-12-10.
- **An agent moves working files unasked** when applying the advice. Design
  6a's sentence in the `configure` skill covers agents; the guide's wording
  covers people.

## Notes

The examples in `docs/guide/configuration.md` that this item edits are also
in TCW-192's scope (real output from TCW-191's examples), which edits only
sample output blocks; this item edits binding examples and prose. TCW-195
also edits `docs/guide/configuration.md` and `README.md` (Design 9). If any
two are open at once, whichever lands second rebases.

Revised 2026-12-10 after an adversarial review (review-196): personal hook
example, test 9, key references named by role, suggested subfolders, the
two-name commitment, the agent sentence, the broken table, the UC-3 gap, and
corrected wording and citations. Decided by the user later on 2026-12-10:
the guide suggests the `lifecycle/` and `procedures/` subfolders (Design 1,
5); `generate:` scripts belong in `.tcw/hooks/` too (Design 1); TCW never uses
the two names itself, and where a project keeps these files is its
maintainer's choice (Non-goals, Design 1). Nothing in this spec still waits on
the user. TCW-195 also moves this repository's `require_artifact.py` `pre`
script to `.tcw/hooks/`; no user-facing text names that script, so nothing
here changes for it.

Revised again 2026-12-10 after the TCW-197 review: the user decided the
configuration-key reference stays in `skills/configure/references/`, so this
spec names `work.md` and `personal.md` there directly instead of by role.

Revised 2026-12-11 at plan: the spec said the suggested `lifecycle/` and
`procedures/` subfolders were the layout TCW-191's examples use, and that the
examples already matched. They do not: `examples/unary/bookshelf` keeps its
prompt files directly in `.tcw/prompts/` and runs its `generate:` script from
`.tcw/prompts/plan-context.sh`, where the user decided such scripts belong in
`.tcw/hooks/`. TCW-191's spec says its examples follow this item's folders,
and the guide would otherwise recommend one layout while TCW's own example
shows another. Corrected Designs 1, 5 and 9; added Design 5a (move the
example's files, update its configuration, script, README and tests, and
tighten `test_prompt_files_under_prompts` so a script must be under
`.tcw/hooks/`), criterion 14 with its coverage row, and the documentation
entries in Design 8, `examples/<setup>/README.md` among them. Decided by the
user, through the session lead, 2026-12-11.
