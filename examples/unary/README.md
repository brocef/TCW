# The `unary` example: one project on its own

This setup is a single TCW project, `bookshelf`, with no parents and no
children: the system a small library might use to lend books to its members.
It shows everything one project can do on its own, which is the most common
way TCW is used.

```
examples/unary/
└── bookshelf/                      project `bookshelf`
    ├── .tcw/
    │   ├── tcw-config.yaml         the project's configuration
    │   ├── hooks/                  scripts TCW runs: hooks, and the script
    │   │                           whose output joins the plan instructions
    │   └── prompts/
    │       ├── lifecycle/          text added to the stage instructions
    │       └── procedures/         text added to a procedure
    ├── docs/taxonomy/              the project's words and features
    ├── docs/capabilities/          what a member or librarian can do
    ├── docs/work/                  the work items
    └── personal-config.example.yaml
```

## Before you run anything

**Run every command inside `examples/unary/bookshelf`.** The folders above
it, `examples/unary/` and `examples/`, are not TCW projects, so a `tcw`
command run there would find the TCW repository's own project instead. Every
command block below starts with the `cd` it needs, written from the root of
the TCW repository.

**Commands that write change the checked-in files.** Reading commands
(`list`, `show`, `validate`, `stage prompt` and the like) change nothing.
Commands that write (`new`, `advance`, `set`, `rename` and the like) change
files in `examples/unary/bookshelf`. To try them, copy the setup somewhere
else first and run them in the copy, or afterwards put the example back with
`git checkout -- examples/` and remove any new files that `git status` lists.

To browse the project in a web page instead, `tcw serve` run in
`examples/unary/bookshelf` opens TCW's viewer.

## What it shows

The numbers are the rows of the feature list in the TCW-191 spec.

### 1. Taxonomy: words, features, labels and a nested entry

Open `bookshelf/docs/taxonomy/`. `book`, `member`, `shelf` and `loan` are
vocabulary terms, the words the project uses. `lending` and `catalogue` are
features, each naming the words it works with. `loan/due-date` sits inside
`loan`, and every term carries an `area` label.

```sh
cd examples/unary/bookshelf
tcw taxonomy list
tcw taxonomy show loan/due-date
tcw taxonomy show lending
tcw taxonomy list --label area=lending
```

### 2. Capabilities: every status and every field

Open `bookshelf/docs/capabilities/`. There is a capability with each of the
five statuses. `lending/borrow-a-book/renew` is `Partial`, so it says what is
missing in `Gaps`, and it sits under `lending/borrow-a-book`.
`lending/fines` is `Blocked`, so it names what blocks it in `Blocked by`.
`lending/borrow-a-book` uses `Subject`, `Feature`, `Priority`, `Lifecycle`,
`Roles` (pointing at `roles/member`) and `When` (pointing at
`conditions/book-on-shelf`). `catalogue/search-the-catalogue` is
`Deprecated` and names what replaced it in `Superseded by`.

```sh
cd examples/unary/bookshelf
tcw capabilities list --status Partial
tcw capabilities show lending/borrow-a-book
tcw capabilities show lending/borrow-a-book/renew
tcw capabilities show lending/fines
tcw capabilities show catalogue/search-the-catalogue
```

### 3 and 4. Work items at every stage, and their details

Open `bookshelf/docs/work/`. There is at least one item at each stage:
inbox, request (two), spec, plan, implement, review, qa, completed and
discarded. The
completed one, "Borrow a book", also has a postmortem document
(`postmortem/postmortem.md`), since `postmortem` is a side stage no item is
moved into, and a `capabilities.yaml` naming the capability it changed.

"Reserve a book" shows an item's details: its priority, effort, complexity,
tag and assignee, two comments (in `comments/`), an implement round and a
handoff (in `implement/`), and a child item nested in its folder. "Search by
author" is blocked by it. The last command below does not print the
handoff: it prints the path at which the next handoff would be written.

```sh
cd examples/unary/bookshelf
tcw work list --all
tcw work show 2026-12-10-reserve-a-book
tcw work show 2026-12-10-search-by-author
tcw work path 2026-12-10-reserve-a-book implement --handoff
```

### 5. Stage prompts built from every kind of binding

Open `bookshelf/.tcw/tcw-config.yaml`, under `work.stages`. Each stage's
`prompt` list starts with `inherit: true`, which keeps TCW's own
instructions, and then adds the project's:

- `request`: a `blob:`, text written in place;
- `spec`: a `file:` (`.tcw/prompts/lifecycle/spec.md`), and two `blob:`
  entries limited with `when:`, one for items tagged `bug` and one for every
  other item;
- `plan`: a `generate:` script, `.tcw/hooks/plan-context.sh`, whose output
  becomes text; it reads the `TCW_CONFIG_DIR` variable;
- `implement`: a `file:`, `.tcw/prompts/lifecycle/implement.md`, which uses
  the `{{tcw:request}}` marker to quote the item's request;
- `review`: a `skill:`, `code-review`.

```sh
cd examples/unary/bookshelf
tcw work lifecycle
tcw work stage prompt spec 2026-12-10-fix-renewals-counting-the-wrong-day
tcw work stage prompt spec 2026-12-10-show-a-book-s-shelf-on-its-page
tcw work stage prompt plan 2026-12-10-show-a-book-s-shelf-on-its-page
tcw work stage prompt implement 2026-12-10-reserve-a-book
```

### 6. Hooks: one that can refuse a move, and one that records it

Open `bookshelf/.tcw/hooks/`. `require-acceptance-criteria.sh` is a `pre`
hook on `plan`: it refuses to let an item into `plan` unless its spec has an
`## Acceptance criteria` section, and says why. Because a `pre` hook also
runs on `--dry-run`, it only reads. `log-move.sh` is a `post` hook on every
stage: after each move it adds a line such as `spec -> plan` to
`resources/moves.log` in the item's folder. The project's `.gitignore` keeps
that log out of git. The folder also holds `plan-context.sh`, the
`generate:` script of row 5: TCW runs it too, so it is kept with the hooks.

None of these scripts runs git. These examples sit inside the TCW repository, so a
hook that committed would write to TCW's own history. For a hook that
commits each item after it moves, see "Example: keeping git in step with each
stage change" in `docs/guide/configuration.md`.

"Fix renewals counting the wrong day" is at `spec`, and its spec has no
acceptance criteria. Asking whether it may move shows the refusal, and
changes nothing:

```sh
cd examples/unary/bookshelf
tcw work advance 2026-12-10-fix-renewals-counting-the-wrong-day --dry-run
```

### 7. A procedure extended with the project's own text

`work.procedures.create-work` in `bookshelf/.tcw/tcw-config.yaml` keeps
TCW's text (`inherit: true`) and adds
`.tcw/prompts/procedures/create-work.md` after it.

```sh
cd examples/unary/bookshelf
tcw work procedure create-work
```

### 8. Tags and documentation entries

`work.tags` registers `bug`, `feature` and `docs`. `work.documentation`
lists the documents a change must keep up to date, and
`.tcw/prompts/lifecycle/implement.md` puts them in the implement
instructions with the `{{tcw:documentation}}` marker. The two entries name
the library system's own `README.md` and `docs/changelog.md`. The changelog
is here, but the README is left out, because the example has no code for it to describe; TCW
does not require a listed document to exist.

```sh
cd examples/unary/bookshelf
tcw work tags list
tcw work docs
```

### 9. Limits on hooks

`work.hooks` sets `timeout` (60 seconds) and `output-cap` (16384 bytes). A
hook that runs longer than the timeout is stopped, and the move it was
checking is refused. `--origin` says where each setting came from.

```sh
cd examples/unary/bookshelf
tcw project config --origin
```

### 10. Personal configuration

`bookshelf/personal-config.example.yaml` is a personal configuration file:
your name, which `--assign-me` uses, and a line of your own added to the
implement instructions. A personal file is never committed, so the example
ships as a template. Copy it to `.tcw/tcw-config.local.yaml`, which
`.tcw/.gitignore` keeps out of git, and the commands below use it (the
`edit` writes):

```sh
cd examples/unary/bookshelf
cp personal-config.example.yaml .tcw/tcw-config.local.yaml
tcw project config --origin
tcw work edit 2026-12-10-show-a-book-s-shelf-on-its-page --assign-me
tcw work stage prompt implement 2026-12-10-show-a-book-s-shelf-on-its-page
```

### 11. Overriding one setting with an environment variable

A variable named `TCW_<KEY>__<PROJECT>` sets one personal key for one
project. `TCW_USER_NAME__BOOKSHELF` sets `user.name` in `bookshelf`, and
`--origin` names the variable. Only the keys a personal file may set can be
set this way: a variable naming a shared key, such as
`TCW_WORK_HOOKS_TIMEOUT__BOOKSHELF`, stops every command.

```sh
cd examples/unary/bookshelf
TCW_USER_NAME__BOOKSHELF="Sam Example" tcw project config --origin
```

(That line starts with the variable, so it is the one command here that does
not start with `tcw`.)

### 12. A clean `tcw validate`

```sh
cd examples/unary/bookshelf
tcw validate
```

### 33. Links between objects

The body of `catalogue/find-a-book` links to the term `book` and to the
capability it replaces with `tcw://` addresses, such as
`tcw://bookshelf.taxonomy/book`. `tcw validate` checks that each one names
something that exists.

```sh
cd examples/unary/bookshelf
tcw capabilities show catalogue/find-a-book
tcw validate
```

### 34. The checks TCW makes on every move

Two checks are built in. Moving an item out of `implement`, the records
check, confirms that what its `capabilities.yaml` declares is in the
records. Moving an item into `completed`, the completion check, confirms
that every verdict it needs is `accepted`. Neither refuses anything in the
example as it is checked in, so seeing them refuse takes a copy.

What a reader can see in place is the check that comes before both: an item
at a stage that takes a verdict cannot move forward until that verdict is
written and accepted. "Renew a loan online" is at `qa` with no qa verdict
yet, so asking whether it may move refuses, both to its next stage and
straight to `completed`. "Reserve a book" is at `implement` and declares no
records, so the records check lets it through:

```sh
cd examples/unary/bookshelf
tcw work advance 2026-12-10-renew-a-loan-online --dry-run
tcw work advance 2026-12-10-renew-a-loan-online --to completed --dry-run
tcw work advance 2026-12-10-reserve-a-book --dry-run
```

To see the two built-in checks refuse, copy the setup elsewhere and, in the
copy:

- **The completion check:** give "Renew a loan online" an accepted qa
  verdict (`qa/round-1.md` with `verdict: accepted` and `judges: 1` in its
  front matter) and delete its `review/round-1.md`. The first command above
  then refuses with "completion gate: review: the current verdict is none".
- **The records check:** give "Reserve a book" a `capabilities.yaml` whose
  `new:` names a capability that does not exist, by its full identifier
  (`bookshelf.capabilities/catalogue/no-such-thing`). The last command above
  then refuses with "records gate: … declared new but not in the ledger".

### 35. Forcing a move

`--force` with a `--reason` moves an item past a refusing check, and records
the reason and what it went past in a comment. This writes:

```sh
cd examples/unary/bookshelf
tcw work advance 2026-12-10-fix-renewals-counting-the-wrong-day --force --reason "agreed with the reporter"
tcw work show 2026-12-10-fix-renewals-counting-the-wrong-day
```

### 36. Discarding an item, and reopening it

"Barcode scanner support" was discarded with a reason, which its comments
record. Reopening a finished item needs a reason too. This writes:

```sh
cd examples/unary/bookshelf
tcw work show 2026-12-10-barcode-scanner-support
tcw work advance 2026-12-10-barcode-scanner-support --to request --reason "the library bought scanners"
```

### 37. Renaming and moving

Each component can rename an object and move it to another folder, and TCW
updates every reference to it in the project. These write:

```sh
cd examples/unary/bookshelf
tcw taxonomy rename shelf bookcase
tcw taxonomy move loan/due-date --top
tcw capabilities rename lending/fines late-fines
tcw capabilities move catalogue/print-labels --into lending
tcw work rename 2026-12-10-search-by-author search-by-author-or-title
tcw work move 2026-12-10-reserve-a-book/2026-12-10-notify-a-member-when-a-reserved-book-is-back --top
```
