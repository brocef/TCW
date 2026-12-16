"""Every `tcw` verb and flag named in the docs actually exists in the CLI.

The defect this catches shipped three times undetected: `tcw work
audit-work-backlog`, `tcw work consolidate-plans --apply --delete`, and `tcw work
edit --pr` were all documented in `README.md` and the agent-facing
`skills/work/references/commands.md` without ever existing. Two of them were
AI-driven workflows that live as slash commands, written up as if they were CLI
subcommands; the third was pure invention.

Agent-facing docs are the worst place for this: an agent reads `commands.md`,
runs the verb, and gets an argparse error instead of the workflow.

Scope, files: every Markdown file git knows about — tracked or merely untracked
and not ignored — except the archival trees named in `ARCHIVAL`. Derived by
exclusion on purpose: an inclusion list is a scope that can be got wrong, and
this one was, twice. A new documentation tree is covered the moment the file
exists, with no edit here.

Scope, parsing: this parses `tcw`-prefixed invocations out of backtick spans and
fenced blocks. Prose that describes a command without writing it out slips past,
so a green run means "names no nonexistent verb", not "the docs are correct".
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.doc_vocabulary import blocks, joined, chdir_problem, without_chdir

REPO = Path(__file__).resolve().parent.parent

# Documents that record what was true at a point in time, and are therefore
# expected to name commands that no longer exist. Trailing slashes are
# load-bearing: without one, `docs/work/` would also swallow any live file
# whose path begins `docs/work`, such as a `docs/work-<topic>.md`.
ARCHIVAL = (
    "docs/work/",           # lifecycle artifacts, frozen once written
    "docs/development/history/",  # the retired build-phase specs and the
                                  # record of TCW's own migration to 3.0
    "docs/changelogs/",     # historical entries, correct as of their version
    "docs/release-notes/",  # same
    # A migration guide's "before" column names the command being migrated away
    # from, so it documents a surface that by definition no longer exists.
    "docs/upgrading/",
    # The pointer files left at the guides' old paths, directly under `docs/`
    # (TCW-195). Not a trailing-slash tree.
    "docs/migration-guide-",
)


def _doc_files() -> list[Path]:
    """Every non-archival Markdown file, per git.

    git rather than `rglob` for two reasons: `.gitignore` already declares what
    is not source (`node_modules/`, `.venv/`, build output, the gitignored
    `docs/work/completed/`), so the exclusions above stay a short list of
    *archives* rather than growing a second list of *junk*; and `--others` keeps
    a brand-new unstaged doc in scope, which is what makes "a new tree is
    covered immediately" literally true.
    """
    out = subprocess.run(
        ["git", "-C", str(REPO), "ls-files",
         "--cached", "--others", "--exclude-standard", "-z", "--", "*.md"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    # Repo-relative POSIX paths, so matching does not depend on the invoking cwd.
    return sorted(REPO / p for p in out.split("\0")
                  if p and not p.startswith(ARCHIVAL))


DOC_FILES = _doc_files()

# `tcw` must be followed by whitespace to count as an invocation. `\btcw\b` also
# matches the `tcw` inside `tcw-cli` — `-` is a non-word character — so a span
# documenting some *other* command that merely names the distribution, as
# `pipx install --force tcw-cli` does, was parsed as a `tcw` invocation and its
# flags checked against tcw's. Anchoring on the whitespace is what separates
# "runs tcw" from "mentions tcw".
# Code spans are read over a block of joined lines (`tests.doc_vocabulary.blocks`,
# pre-freeze clean-up Design 11), as Markdown reads them: a span may cross a
# single line break, which reads as a space, so a command wrapped inside its
# backticks is checked. A block ends at a blank line, at a fence, and around a
# table row, list item or heading, so an unpaired backtick can never pair with
# one in a different paragraph, row, item or heading — which is what once
# reunited a `tcw` and a verb from different sentences, when the scan read the
# whole file. Backtick runs pair left to right with the next run of the same
# length; one that never finds its partner is a literal backtick.
INVOCATION = re.compile(r"\btcw(?=[ \t])")
BACKTICKS = re.compile(r"`+")
FENCE = re.compile(r"^```.*?^```", re.M | re.S)
PIPED = re.compile(r"\|\s*(?=tcw )")
WORD = re.compile(r"[a-z][a-z0-9-]*$")
FLAG = re.compile(r"--[a-z][a-z-]*")


def code_spans(text: str) -> list[str]:
    """Every code span's text in `text`, each block's lines joined first."""
    spans = []
    for block in blocks(text):
        whole, _ = joined(block)
        runs = list(BACKTICKS.finditer(whole))
        i = 0
        while i < len(runs):
            closing = next((j for j in range(i + 1, len(runs))
                            if len(runs[j].group()) == len(runs[i].group())), None)
            if closing is None:
                i += 1                   # a literal backtick
                continue
            spans.append(whole[runs[i].end():runs[closing].start()])
            i = closing + 1
    return spans


def _invocations(text: str) -> list[str]:
    """Every documented `tcw …` command, from backticks and fenced blocks alike.

    Fenced blocks matter as much as backticks: README's command reference is one,
    and two of the three phantom verbs this test exists for live there.
    """
    found = [span for span in code_spans(text) if INVOCATION.search(span)]
    for block in FENCE.findall(text):
        lines = [line.strip() for line in block.splitlines()[1:-1]]
        # A block written as a terminal session, with each command after a
        # `$ ` prompt, holds output too; only its `$ ` lines are commands. Its
        # output can itself start `tcw `, such as an error naming the command.
        prompted = any(line.startswith("$ ") for line in lines)
        for line in lines:
            if prompted:
                if not line.startswith("$ "):
                    continue
                line = line[2:]
                # Text given on standard input is piped in from `printf`.
                if (piped := PIPED.search(line)) is not None:
                    line = line[piped.end():]
            line = line.split("#", 1)[0].strip()      # drop trailing comments
            if line.startswith("tcw "):
                found.append(line)
    return found


def _help(argv: list[str]) -> str:
    """`--help` text, or "" when the command path doesn't exist.

    Invokes **this repository's** CLI, not the `tcw` on PATH. Those are routinely
    different trees: the editable install registers an import hook pinned to the
    primary checkout, so in a git worktree the `tcw` console script runs the other
    checkout's source. This test then measures whether the *installed* CLI matches
    *these* docs, which is not a question anyone wanted answered — a command added
    in a worktree reads as "no such verb" however correct it is.

    `sys.path.insert(0, REPO)` does win here, which is why this works; a leading
    path entry beats the editable install's finder for a plain `import tcw`.
    """
    script = (f"import sys; sys.path.insert(0, {str(REPO)!r}); "
              f"from tcw.cli import _write_utf8, main; _write_utf8(); "
              f"sys.exit(main({[*argv, '--help']!r}))")
    r = subprocess.run([sys.executable, "-c", script],
                       capture_output=True, text=True, encoding="utf-8", cwd=REPO)
    return r.stdout + r.stderr if r.returncode == 0 else ""


def _subcommands(text: str) -> list[str]:
    """The subcommand names in a `--help`, or [] for a leaf command.

    argparse spells subparser choices `{a,b,c}` in the usage line's positional
    slot — but it spells a *flag's* choices the same way. Two disguises to strip
    before looking, or a value set gets walked as if it were a subcommand:

    - optional flags, bracketed — `[--status {backlog,active,…}]`
    - **required** flags, which argparse renders bare — `--resolution
      {done,duplicate,…}` on `tcw work complete`. This one bites hardest:
      `tcw work complete done --help` returns `complete`'s own help rather than
      failing, so a bad walk recurses until the stack gives out.

    What survives both is positional, i.e. genuine subcommands.
    """
    usage = text.split("\n\n", 1)[0]
    positional = re.sub(r"--[a-z][a-z-]*\s*\{[^}]*\}", "", usage, flags=re.S)
    positional = re.sub(r"\[[^\]]*\]", "", positional, flags=re.S)
    choices = re.search(r"\{([a-z0-9,-]+)\}", positional)
    return choices.group(1).split(",") if choices else []


def _walk(path: list[str], tree: dict[tuple, set[str]]) -> None:
    """Record {command path: its flags} for `path` and every subcommand under it.

    Recursing is what makes nested groups like `tcw work inbox accept` resolve,
    instead of reading `accept` as a flag-bearing verb of `inbox`.
    """
    if tuple(path) in tree or len(path) > 4:   # tcw's real depth is 3; cap so a
        return                                 # formatting change can't hang CI
    text = _help(path)
    if not text:
        return
    tree[tuple(path)] = set(FLAG.findall(text))
    for child in _subcommands(text):
        _walk([*path, child], tree)


@pytest.fixture(scope="module")
def tree() -> dict[tuple, set[str]]:
    """Every valid `tcw …` command path mapped to the flags it accepts."""
    out: dict[tuple, set[str]] = {}
    _walk([], out)
    return out


def _check(span: str, tree: dict[tuple, set[str]]) -> str | None:
    """The problem with this documented invocation, or None."""
    # Same anchor the spans were found with: slicing at the first literal "tcw"
    # would land inside `tcw-cli` in a span like `pipx install tcw-cli && tcw …`.
    tokens = span[INVOCATION.search(span).end():].split()
    if (problem := chdir_problem(tokens)) is not None:
        return problem
    tokens = without_chdir(tokens)
    path: list[str] = []
    for token in tokens:
        if not WORD.match(token):        # <slug>, "text", |, #comment → args start
            break
        if tuple([*path, token]) in tree:
            path.append(token)
            continue
        # An unknown word where the current node has children is a phantom verb.
        if any(len(k) == len(path) + 1 and k[:len(path)] == tuple(path) for k in tree):
            return f"no such verb: tcw {' '.join([*path, token])}"
        break                            # a positional arg, not a subcommand
    known = tree.get(tuple(path), set())
    for flag in FLAG.findall(span):
        if flag not in known:
            return f"no such flag: {flag} on tcw {' '.join(path)}"
    return None


@pytest.mark.parametrize(
    "text, spans",
    [
        ("`pipx install --force tcw-cli`", []),
        ("`pipx install tcw-cli` then `tcw work list`", ["tcw work list"]),
        ("the `tcw-cli` distribution", []),
        ("`tcw work list --status active`", ["tcw work list --status active"]),
        # A terminal session: the command after `$ ` is read, its output is not.
        ("```console\n$ tcw work list --all\nbookshelf.work/x\n```\n",
         ["tcw work list --all"]),
        ("```console\n$ tcw work tags rm bug\n"
         "tcw work tags rm: tag 'bug' is inherited\n```\n",
         ["tcw work tags rm bug"]),
        ("```console\n$ printf 'A note.\\n' | tcw work comment x\n```\n",
         ["tcw work comment x"]),
        ("```console\n$ mv ../a ../b/\n```\n", []),
        # A block with no `$ ` line keeps reading lines that start `tcw `.
        ("```sh\ntcw work list\n```\n", ["tcw work list"]),
    ],
)
def test_only_real_invocations_are_parsed(text, spans):
    """A span naming `tcw-cli` documents pipx, not tcw.

    `\\btcw\\b` matches inside `tcw-cli`, so `pipx install --force tcw-cli` was
    read as a `tcw` invocation and `--force` reported as a nonexistent tcw flag.
    """
    assert _invocations(text) == spans


@pytest.mark.parametrize("doc", DOC_FILES, ids=lambda p: str(p.relative_to(REPO)))
def test_documented_verbs_and_flags_exist(doc, tree):
    problems = []
    for span in _invocations(doc.read_text(encoding="utf-8")):
        if (problem := _check(span, tree)) is not None:
            problems.append(f"`{span}` — {problem}")
    assert not problems, (
        f"{doc.relative_to(REPO)} documents a nonexistent CLI surface:\n  "
        + "\n  ".join(problems)
    )


# ── the other direction: a shipped verb must be documented ───────────────────

# Verbs whose absence from the docs is the defect. This runs the *opposite*
# direction from everything above — that catches a documented verb the CLI does
# not have, and nothing caught a verb the CLI has and the docs do not mention.
# Not derived from the CLI: a list of every subcommand would make this a
# documentation mandate for `tcw work path`, which nobody needs a paragraph for.
# Entries are added when a verb is worth finding by reading rather than by
# `--help`. The prose home for the work commands is `docs/guide/work.md`; the
# README is the pitch and links out to it, so it is not checked here.
DOCUMENTED_VERBS = ("tcw work stage prompt",)


@pytest.mark.parametrize("verb", DOCUMENTED_VERBS)
@pytest.mark.parametrize(
    "doc", ("docs/guide/work.md", "skills/work/references/commands.md")
)
def test_a_shipped_verb_is_findable_in_the_docs(verb, doc):
    assert verb in (REPO / doc).read_text(encoding="utf-8"), \
        f"{doc} never mentions `{verb}`"


# The verbs that move an item and make a Jira ticket an item, checked in the
# work guide only: the other document above, the work skill's `commands.md`,
# is TCW-74's (TCW-75 spec, Design 11).
WORK_GUIDE_VERBS = ("tcw work advance", "tcw work discard", "tcw work tickets adopt")


@pytest.mark.parametrize("verb", WORK_GUIDE_VERBS)
def test_the_work_guide_names_each_verb_that_moves_an_item(verb):
    doc = "docs/guide/work.md"
    assert verb in (REPO / doc).read_text(encoding="utf-8"), \
        f"{doc} never mentions `{verb}`"


# ── configuration keys the 3.0 parser refuses ────────────────────────────────

# The keys TCW-69's parser removed, spelled as documents write them. Read from
# the parser's own table, so a key it starts refusing is checked from then on.
from tcw.work.config import _REMOVED_WORK_KEYS  # noqa: E402

KEY_SPELLING = re.compile(
    r"\bwork\.(" + "|".join(re.escape(k) for k in _REMOVED_WORK_KEYS) + r")\b")
# The top-level key TCW-73 renamed to `projects`.
from tcw.store.base import RETIRED_PROJECTS_KEY  # noqa: E402

# Not inside a longer name: a capability slug such as `list-connected-projects`,
# a path through one, or a heading's `#connected-projects` anchor is not the key.
TOP_KEY_SPELLING = re.compile(rf"(?<![\w/#-]){re.escape(RETIRED_PROJECTS_KEY)}(?![\w-])")


def test_the_top_key_pattern_matches_the_key_and_not_a_slug():
    for text in ("the `connected-projects` key", "connected-projects:\n  children:",
                 "connected-projects."):
        assert TOP_KEY_SPELLING.search(text), text
    for text in ("cli/list-connected-projects", "declare-a-connected-projects-home",
                 "docs/capabilities/cli/connected-projects/meta.yaml",
                 "connected-projectsx", "(#connected-projects)"):
        assert not TOP_KEY_SPELLING.search(text), text


@pytest.mark.parametrize("doc", DOC_FILES, ids=lambda p: str(p.relative_to(REPO)))
def test_documents_name_no_refused_key(doc):
    text = doc.read_text(encoding="utf-8")
    named = {f"work.{m.group(1)}" for m in KEY_SPELLING.finditer(text)}
    named |= {m.group(0) for m in TOP_KEY_SPELLING.finditer(text)}
    unexpected = sorted(named)
    assert not unexpected, (f"{doc.relative_to(REPO)} names configuration keys "
                            f"TCW 3.0 refuses: {', '.join(unexpected)}")


# ── spans over joined lines (pre-freeze clean-up, V6) ────────────────────────


def test_a_command_wrapped_inside_its_backticks_is_one_command(tree):
    [span] = _invocations("Run `tcw work\nlist --bogus` to see it.\n")
    assert span == "tcw work list --bogus"
    assert _check(span, tree) == "no such flag: --bogus on tcw work list"


@pytest.mark.parametrize("span", [
    "tcw -C <folder> work new --parent",
    'tcw -C <folder> work new "<title>" --parent <slug>',
    'tcw -C <folder> work new "<title>" --parent <full id>',
    "tcw -C <folder>",
    'tcw -C tcw://<parent>.path/ work new "capability wording: <name>"',
    'tcw -C tcw://<id>.path/ work new "<title>" --parent <slug>',
])
def test_the_replacement_texts_name_working_commands(tree, span):
    """TCW-114 plan Step 7: each text that replaced a removed option."""
    assert _check(span, tree) is None


@pytest.mark.parametrize("span", [
    "tcw -C <target> work new --project x",
    "tcw -C <its folder> work new --parent",
    'tcw -C <its folder or tcw://<id>.path/> work new "<title>" --parent <slug>',
    "tcw work edit <a> --blocks <b>",
])
def test_a_removed_option_or_a_phrase_target_is_refused(tree, span):
    assert _check(span, tree) is not None


def test_minus_c_and_its_target_are_skipped(tree):
    """TCW-114 Design 4.1: the target is one token."""
    assert _check('tcw -C <target> work new "<title>" --parent <slug>', tree) is None
    assert _check("tcw -C tcw://<id>.path/ -C sub work list", tree) is None
    assert _check("tcw -C <target> work new --no-such-flag", tree) == \
        "no such flag: --no-such-flag on tcw work new"


@pytest.mark.parametrize("text", [
    "An unpaired ` here.\n\nThen `tcw work list` there.\n",           # a blank line
    "| a ` b |\n| `tcw work list` |\n",                               # table rows
    "- an item with a `\n- `tcw work list`\n",                         # list items
    "1. an item with a `\n2. `tcw work list`\n",
    "# A heading with a `\n`tcw work list`\n",                         # a heading
])
def test_an_unpaired_backtick_does_not_pair_across_a_boundary(text):
    assert _invocations(text) == ["tcw work list"]


def test_spans_are_not_joined_across_a_blank_line():
    assert _invocations("`tcw work\n\nlist`\n") == []


def test_backtick_runs_pair_with_their_own_length():
    assert _invocations("``tcw work list --x ` y``\n") == ["tcw work list --x ` y"]
