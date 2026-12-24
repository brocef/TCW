"""Plugin manifests parse, and the version is in lockstep across all 5 files.

The single automated guard against *authoring* drift (runtime cache-vs-installed
drift is the setup skill's job, not this test's).
"""
import json
import re
import os
import subprocess
import sys
import tomllib

from pathlib import Path

import pytest

import tcw
from tests.skill_files import front_matter

REPO = Path(__file__).resolve().parent.parent

CLAUDE_PLUGIN = REPO / ".claude-plugin" / "plugin.json"
CLAUDE_MARKET = REPO / ".claude-plugin" / "marketplace.json"
CODEX_PLUGIN = REPO / ".codex-plugin" / "plugin.json"
AGENTS_MARKET = REPO / ".agents" / "plugins" / "marketplace.json"

ALL_MANIFESTS = [CLAUDE_PLUGIN, CLAUDE_MARKET, CODEX_PLUGIN, AGENTS_MARKET]


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def test_all_manifests_exist_and_parse():
    for m in ALL_MANIFESTS:
        assert m.is_file(), f"missing manifest: {m}"
        _load(m)  # raises on malformed JSON


def test_five_version_fields_agree():
    pyproject = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    versions = {
        "pyproject.toml": pyproject["project"]["version"],
        "tcw/__init__.py": tcw.__version__,
        ".claude-plugin/plugin.json": _load(CLAUDE_PLUGIN)["version"],
        ".claude-plugin/marketplace.json": _load(CLAUDE_MARKET)["plugins"][0]["version"],
        ".codex-plugin/plugin.json": _load(CODEX_PLUGIN)["version"],
    }
    assert len(set(versions.values())) == 1, f"version drift: {versions}"


def test_agents_marketplace_carries_no_version():
    """Deliberately version-free (per spec) — keep it that way so it never
    becomes a 6th drift source."""
    data = _load(AGENTS_MARKET)
    assert "version" not in data
    assert all("version" not in p for p in data.get("plugins", []))


def test_claude_agents_key_is_md_files_not_a_directory():
    """Claude's schema accepts only `.md` file paths for `agents` (unlike
    `skills`/`commands`, which take directories). A directory there fails
    install with "agents: Invalid input"; omitting the key auto-loads agents/."""
    agents = _load(CLAUDE_PLUGIN).get("agents")
    paths = [agents] if isinstance(agents, str) else (agents or [])
    assert all(p.endswith(".md") for p in paths), f"agents must be .md files: {agents}"


NUMBER_WORDS = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
    7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve",
    13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen",
    17: "seventeen", 18: "eighteen", 19: "nineteen", 20: "twenty",
}


def _names_missing_from(blob: str, names) -> list[str]:
    """Which of `names` the description does not mention, matching each only as
    a **backticked name** rather than as a bare substring or bare word.

    The distinction is load-bearing. `work` is a substring of `work-stage` and
    `work-create`, and without the plugin-id prefix several names are also
    ordinary words: "work" sits inside "framework" and "work item", and
    "taxonomy" and "capabilities" in the manifest's keywords. Any looser match
    finds the name somewhere else and reports it present when the enumeration
    never names it, so the guard for that skill would be dead — its name could
    be deleted from the description with the suite green.
    """
    return [n for n in names if f"`{n}`" not in blob]


def test_the_codex_description_counts_the_skills_it_ships():
    """The Codex manifest describes the plugin in prose and enumerates every
    skill by name. Prose does not check itself: it said "eight skills" and named
    eight while nine shipped, so the newest one was undiscoverable to anyone
    reading the description — which is the whole audience for it.

    Both halves are checked, because either can rot alone: a skill added without
    touching the sentence leaves the count wrong, and a count bumped without
    naming the skill leaves the list short.
    """
    import json
    desc = json.loads((REPO / ".codex-plugin" / "plugin.json").read_text())
    blob = desc["interface"]["longDescription"]
    names = sorted(p.parent.name for p in (REPO / "skills").glob("*/SKILL.md"))
    word = NUMBER_WORDS[len(names)]
    assert f"{word} skills" in blob, (
        f"the Codex description does not say '{word} skills' for the "
        f"{len(names)} that ship: {', '.join(names)}")
    missing = _names_missing_from(blob, names)
    assert not missing, f"shipped but unnamed in the description: {missing}"


def test_a_shared_name_or_plain_word_cannot_stand_in_for_a_skill_name():
    """The guard above, guarded. `work` is a prefix of `work-stage` and an
    ordinary word, so under a looser match dropping the `work` skill from the
    description was invisible: its name was still found, inside a longer name
    or in the surrounding prose.

    Asserting on the real description would not catch a revert — it names every
    skill, so every matcher agrees on it. This asserts the discrimination
    directly, on a blob that names only the longer skill and uses the word.
    """
    blob = "a framework for tracking work; among them `work-stage`"
    assert _names_missing_from(blob, ["work-stage"]) == []
    assert _names_missing_from(blob, ["work"]) == ["work"]


SHIPPED_SKILLS = sorted((REPO / "skills").glob("*/SKILL.md"))
SHIPPED_AGENTS = sorted((REPO / "agents").glob("*.md"))


@pytest.mark.parametrize("skill", SHIPPED_SKILLS, ids=lambda p: p.parent.name)
def test_every_skill_has_name_and_description_frontmatter(skill):
    """Codex refuses to load a skill whose SKILL.md lacks `---` frontmatter with
    a name and description; Claude silently tolerates it, so only a test catches
    the drop."""
    assert {"name", "description"} <= set(front_matter(skill)), (
        f"{skill} frontmatter lacks name/description")


@pytest.mark.parametrize("skill", SHIPPED_SKILLS, ids=lambda p: p.parent.name)
def test_skill_frontmatter_name_matches_its_directory(skill):
    """A skill's declared `name` is the directory it sits in.

    The test above checks `name` is *present*, never that it agrees with the
    path — which is exactly what lets a directory rename land half-done. Move
    `skills/<old>/` to `skills/<new>/` and leave `name: <old>` behind and the
    whole suite stays green, while the two harnesses disagree about what the
    skill is called.
    """
    front = front_matter(skill)
    assert front["name"] == skill.parent.name, (
        f"{skill} declares name={front['name']!r} but sits in "
        f"{skill.parent.name!r} — a rename left the frontmatter behind")


def test_no_shipped_name_repeats_the_plugin_id():
    """A skill or agent name does not repeat the namespace that already qualifies
    it. Claude invokes a skill as `/<plugin>:<skill>` and Codex as
    `$<plugin>:<skill>`, so a `tcw-` prefix on the skill's own name produced
    `/tcw:tcw-work` — four characters and a stutter distinguishing nothing.

    Stated as the general rule, read from the manifest rather than hardcoded, so
    it keeps holding if the plugin is ever renamed and it refuses the prefix
    creeping back one skill at a time.
    """
    plugin_id = _load(CLAUDE_PLUGIN)["name"]
    stutter = f"{plugin_id}-"
    offenders = sorted(
        [s.parent.name for s in SHIPPED_SKILLS if s.parent.name.startswith(stutter)]
        + [a.stem for a in SHIPPED_AGENTS if a.stem.startswith(stutter)])
    assert not offenders, (
        f"these repeat the plugin id {plugin_id!r}, which the namespace already "
        f"supplies: {offenders}")


@pytest.mark.parametrize("agent", SHIPPED_AGENTS, ids=lambda p: p.stem)
def test_agent_frontmatter_name_matches_its_file(agent):
    """The same agreement, for the subagents. `agents/` carries no manifest —
    Claude auto-loads the directory — so the filename and the declared name are
    the only two statements of an agent's identity, and nothing else compares
    them."""
    front = front_matter(agent)
    assert front["name"] == agent.stem, (
        f"{agent} declares name={front['name']!r} but is filed as "
        f"{agent.stem!r} — a rename left the frontmatter behind")


def test_hooks_manifest_wires_one_executable_session_start_script():
    """The SessionStart install hook. Claude loads `hooks/hooks.json` by
    convention and rejects the plugin if the manifest names it again; nothing
    outside this test catches that, nor the script losing its executable bit —
    a hook that cannot run fails silently."""
    assert "hooks/hooks.json" not in json.dumps(_load(CLAUDE_PLUGIN).get("hooks")), (
        "hooks/hooks.json is loaded by convention; naming it in the manifest is a "
        "duplicate-hooks load error"
    )
    hooks_file = REPO / "hooks" / "hooks.json"
    assert hooks_file.is_file(), f"missing hooks file: {hooks_file}"
    entries = _load(hooks_file)["hooks"]["SessionStart"]
    commands = [h["command"] for e in entries for h in e["hooks"]]
    assert len(commands) == 1, f"expected exactly one SessionStart hook: {commands}"
    script = REPO / commands[0].replace('"${CLAUDE_PLUGIN_ROOT}"/', "")
    assert script.is_file(), f"hook command is not a file: {script}"
    # A Windows file system has no executable bits; the mode that ships is the
    # one git records.
    mode = subprocess.run(["git", "-C", str(REPO), "ls-files", "-s", "--",
                           script.relative_to(REPO).as_posix()],
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert mode.startswith("100755 "), f"hook command is not executable: {script}"
    if sys.platform != "win32":
        assert os.access(script, os.X_OK), f"hook command is not executable: {script}"


def test_hooks_manifest_wires_the_stage_prompt_guard_on_bash():
    """The guard that refuses a shortened stage prompt runs before every Bash
    call, from an executable script in the plugin."""
    entries = _load(REPO / "hooks" / "hooks.json")["hooks"]["PreToolUse"]
    command = '"${CLAUDE_PLUGIN_ROOT}"/scripts/stage_prompt_guard.sh'
    wired = [e for e in entries if e.get("matcher") == "Bash"
             and any(h.get("type") == "command" and h.get("command") == command
                     for h in e["hooks"])]
    assert len(wired) == 1, f"expected one Bash entry running the guard: {entries}"
    script = REPO / command.replace('"${CLAUDE_PLUGIN_ROOT}"/', "")
    assert script.is_file(), f"hook command is not a file: {script}"
    # A Windows file system has no executable bits; the mode that ships is the
    # one git records.
    mode = subprocess.run(["git", "-C", str(REPO), "ls-files", "-s", "--",
                           script.relative_to(REPO).as_posix()],
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert mode.startswith("100755 "), f"hook command is not executable: {script}"
    if sys.platform != "win32":
        assert os.access(script, os.X_OK), f"hook command is not executable: {script}"
    # The wrapper starts the Python guard beside it.
    assert (script.parent / "stage_prompt_guard.py").is_file()


def test_the_mod_is_named_only_where_other_programs_do_not_read_it():
    """Codex rejects the whole of `hooks/hooks.json` when it names a mod, and
    then runs neither shell hook. So the mod is named in a file of its own,
    which only the Claude manifest points to. The empty `hooks` entry there is
    for older Claude Code versions, which fail to load the plugin without it."""
    shell = _load(REPO / "hooks" / "hooks.json")
    assert set(shell) == {"hooks"}
    assert set(shell["hooks"]) == {"SessionStart", "PreToolUse"}

    mod = _load(REPO / "hooks" / "claude-code.json")
    assert mod == {"modules": ["./mod/register.tsx"], "hooks": {}}
    assert (REPO / "hooks" / mod["modules"][0]).is_file()

    assert _load(CLAUDE_PLUGIN)["hooks"] == "./hooks/claude-code.json"
    for other in (CODEX_PLUGIN, AGENTS_MARKET, CLAUDE_MARKET, REPO / "package.json"):
        assert "claude-code.json" not in other.read_text(encoding="utf-8"), other


def test_the_mods_settings_are_on_by_default():
    settings = _load(CLAUDE_PLUGIN)["userConfig"]
    assert {name: (s["type"], s["default"]) for name, s in settings.items()} == {
        "interface": ("boolean", True), "titles_in_replies": ("boolean", True),
        "questions": ("boolean", True), "progress": ("boolean", True),
        "choices": ("boolean", True)}


#: The tools the mod gives the agent, by the name each is registered under.
QUESTION_TOOLS = ("ask_questions", "close_questions")


def test_the_questions_setting_says_what_it_adds():
    """The person accepts the tools, the instructions and the hidden note by leaving
    this setting on, so its description has to name all three."""
    description = _load(CLAUDE_PLUGIN)["userConfig"]["questions"]["description"]
    for said in (*QUESTION_TOOLS, "section to Claude's instructions",
                 "note to your messages that Claude Code does not show",
                 "keeps the questions and your answers in a file in your Claude Code folder"):
        assert said in description


def test_the_progress_setting_says_what_it_shows_and_shares():
    """The person lets their other sessions read what an entry holds by leaving this on."""
    description = _load(CLAUDE_PLUGIN)["userConfig"]["progress"]["description"]
    for said in ("footer", "/tcw-progress", "your other sessions can read", "project",
                 "folder", "work item", "stage", "blocked", "questions are open"):
        assert said in description, said


def test_the_choices_setting_says_what_it_runs_and_keeps():
    """The person accepts a second run of the command by leaving this setting on."""
    description = _load(CLAUDE_PLUGIN)["userConfig"]["choices"]["description"]
    for said in ("/tcw-choices", "runs `tcw work choice` a second time", "two or more work items",
                 "keeps the choice and your answers with the conversation"):
        assert said in description, said


def test_the_interface_setting_names_the_lists_and_the_suggestions():
    """They have no setting of their own, so this one has to say what it turns off."""
    description = _load(CLAUDE_PLUGIN)["userConfig"]["interface"]["description"]
    for said in ("/tcw-work-item", "/tcw-browse", "suggested while you type",
                 "a permission question waits until you pause, for at most 8 seconds"):
        assert said in description, said


def test_the_mod_never_asks_tcw_whether_a_move_would_succeed():
    """It only recognises a dry run that somebody else started (`commands.ts`)."""
    sources = [path for path in (REPO / "hooks" / "mod").glob("*.ts*")
               if ".test." not in path.name]
    assert len(sources) > 20
    named = [path.name for path in sources
             if re.search(r"""["'`]--dry""", path.read_text(encoding="utf-8"))]
    assert named == []


def test_what_outlives_a_shell_command_begins_after_it():
    """Claude Code stops what a listener started before its end when the person presses
    Escape during the call, `tcw` too: the list of items read for it never came. No test of
    the mod's own can raise that, so this holds the order in the source."""
    source = (REPO / "hooks" / "mod" / "calls.ts").read_text(encoding="utf-8")
    _, _, rest = source.partition("const goOn = () => {")
    later, after, _ = rest.partition("$.clock.after(0, goOn)")
    assert after
    for started in ("refreshItems($", "readViewAgain($", "noteChoice($"):
        assert (source.count(started), later.count(started)) == (1, 1), started
    assert "noteCommands($" in later


def test_the_guide_says_what_the_question_list_adds():
    guide = " ".join((REPO / "docs/guide/ai-harness.md").read_text(encoding="utf-8").split())
    _, _, section = guide.partition("## Claude's open questions in view ")
    section, _, _ = section.partition(" ## ")
    for said in (*QUESTION_TOOLS, "a section in Claude's instructions",
                 "Claude Code does not show you the note", "at most 4,500 characters",
                 '"ask" rule for them has no effect',
                 "`PostToolUse` hooks do not see the calls",
                 "2.1.333", "2.1.328", "--fork-session",
                 "/tcw-questions back", "`~/.claude/tcw-questions/`", "`CLAUDE_CONFIG_DIR`",
                 "as plain text", "30 days after", "delete the folder",
                 "read and write the session's file", "`mkdir`",
                 "TCW runs `claude agents --json`", "crashed or been killed",
                 "when a session starts or after `/clear`, and at `/tcw-questions back`",
                 "first `claude` on your `PATH`",
                 "keyboard in the first question that has no answer", "Up, Down", "Page Up, Page Down",
                 "1, in the top line", "puts all your answers in the prompt", "send them with Enter",
                 "reads the prompt box, only when you type 1", "your answers, also those you have not sent",
                 "Going back in the conversation", "Answer in one terminal", "together with its answer",
                 "8,000 characters", "Before Claude Code 2.1.337"):
        assert said in section, said
    for untrue in ("opens the whole list for reading", "not answer in it",
                   "The list only shows", "puts text in the prompt",
                   "your last message is lost", "the list is empty when you resume",
                   "change this list and nothing else",
                   "A session that crashed is not offered"):
        assert untrue not in section, untrue


def test_the_guide_names_every_command_that_gets_suggestions():
    source = (REPO / "hooks/mod/suggest.ts").read_text(encoding="utf-8")
    table = source.partition("const COMMANDS = new Map")[2].partition("\n])")[0]
    commands = re.findall(r'\[\s*"(tcw[:-][\w-]+)",', table)
    assert len(commands) == 7
    guide = " ".join((REPO / "docs/guide/ai-harness.md").read_text(encoding="utf-8").split())
    section = guide.partition("## Suggestions while you type an argument ")[2].partition(" ## ")[0]
    for command in commands:
        assert f"`/{command}`" in section, command
    lists = guide.partition("## Finding items, terms and capabilities ")[2].partition(" ## ")[0]
    for said in ("`/tcw-browse`", "`/tcw-browse taxonomy`", "`/tcw-browse capabilities`",
                 "Shift+Tab", "2.1.334", "never on a timer"):
        assert said in lists, said


def test_the_guide_says_what_following_work_shows_shares_and_runs():
    guide = " ".join((REPO / "docs/guide/ai-harness.md").read_text(encoding="utf-8").split())
    _, _, section = guide.partition("## Following work in progress ")
    section, _, _ = section.partition(" ## ")
    for said in ("`/tcw-progress`", '"Progress of work"', "`claude agents --json`",
                 "`tcw project config`", "every 10 seconds", "ended without closing",
                 "the project's ID, and the folder", "the item's full identifier, its stage",
                 "whether it is blocked", "how many questions are open", "when it was written",
                 "first found the session gone", "no title, no question and no document",
                 "first `claude` on your `PATH`", "`disableAgentView`", "2.1.333", "VS Code",
                 "`not moved`"):
        assert said in section, said
    assert "Five settings of the `tcw` plugin" in guide
    assert "five options are not yet set" in guide


def test_the_guide_says_what_the_list_for_choices_does():
    guide = " ".join((REPO / "docs/guide/ai-harness.md").read_text(encoding="utf-8").split())
    section = guide.partition("## Answering a choice about several items ")[2].partition(" ## ")[0]
    for said in ("`/tcw-choices`", "To answer from a list, type /tcw-choices",
                 "never opens by itself", "two or more work items", "(this project's)",
                 "What these options mean", "No answer now", "Go back", "More",
                 "Type 1 there", "reads the prompt box, only when you type 1",
                 "send it with Enter", "opens when Claude has finished",
                 "Answer it in the chat", "Before 2.1.333", "a second time",
                 "never a qa verdict", '"List for choices"', "keeps your answers",
                 "says or does something else"):
        assert said in section, said


def test_the_guide_says_how_long_a_permission_question_waits():
    """The question used to take the keyboard at once, so the guide may not say that any more."""
    guide = " ".join((REPO / "docs/guide/ai-harness.md").read_text(encoding="utf-8").split())
    section = guide.partition("### Permission questions while you use a view ")[2].partition(" ## ")[0]
    for said in ("1.5 seconds", "at most 8 seconds", "never answers it", "auto mode",
                 "Enter or 1", "Before 2.1.333", "Up and Down", "`PermissionRequest`",
                 "One in `default` does ask you, also while your session is in `dontAsk`",
                 "`permissions.blockReadsOutsideWorkingDirectories`",
                 "`/tcw-questions`", "`/tcw-choices`", "`/tcw-browse`", "`/tcw-work-item`"):
        assert said in section, said
    for untrue in ("In the mode `dontAsk` nothing waits",
                   "Look before you press Enter while Claude works",
                   "in 2.1.299 and 2.1.325 it does not. The same can happen"):
        assert untrue not in guide, untrue


def test_no_shared_text_names_the_question_tools():
    """Only Claude Code has them, and `skills/` and `tcw/` are read by Codex and Pi."""
    named = [path.relative_to(REPO).as_posix()
             for folder in ("skills", "tcw") for path in (REPO / folder).rglob("*")
             if path.is_file() and path.suffix != ".pyc"
             and any(tool.encode() in path.read_bytes() for tool in QUESTION_TOOLS)]
    assert named == []


def test_the_mod_needs_no_installed_packages():
    """The plugin ships as source, and nothing installs packages for it."""
    assert "dependencies" not in _load(REPO / "package.json")


def test_claude_marketplace_carries_publishable_metadata():
    """The server-side marketplace validator behind claude.ai and the desktop
    app is stricter than `claude plugin validate`, and reports every rejection
    as one generic "sync failed" string. Marketplaces that sync carry these
    fields; the ones that failed did not."""
    data = _load(CLAUDE_MARKET)
    assert data.get("description"), "marketplace needs a top-level description"
    owner = data.get("owner", {})
    assert owner.get("name") and owner.get("email"), f"owner needs name + email: {owner}"
    entry = data["plugins"][0]
    assert entry.get("author", {}).get("name"), f"plugin entry needs an author: {entry}"


def test_claude_and_codex_plugin_manifests_agree():
    """Two manifests describing one artifact. Version lockstep is covered above;
    these are the fields that silently drift apart instead."""
    claude, codex = _load(CLAUDE_PLUGIN), _load(CODEX_PLUGIN)
    for field in ("homepage", "repository", "license"):
        assert claude.get(field), f".claude-plugin/plugin.json lacks {field}"
        assert claude[field] == codex.get(field), (
            f"{field} disagrees: claude={claude.get(field)!r} codex={codex.get(field)!r}"
        )


def test_agents_marketplace_source_path_resolves():
    """Codex addresses the plugin by a path relative to the marketplace root.
    Layout-agnostic on purpose: it held for the old `./plugins/tcw` symlink and
    holds for the root-relative `.` that replaced it."""
    path = _load(AGENTS_MARKET)["plugins"][0]["source"]["path"]
    assert (REPO / path).is_dir(), f"agents marketplace source path is not a directory: {path}"


def test_no_tracked_symlink_resolves_to_its_own_ancestor():
    """`plugins/tcw -> ..` used to make the plugin root contain itself. Every
    tree walker that follows symlinks recurses forever on that, and a
    server-side one cannot be configured around the way pytest and setuptools
    were. Asserting the class, not the instance, so it cannot come back under
    another name."""
    out = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "-s", "-z"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    links = [
        REPO / entry.split("\t", 1)[1]
        for entry in out.split("\0")
        if entry and entry.split(" ", 1)[0] == "120000"
    ]
    for link in links:
        target = link.resolve()
        assert target not in link.parents, (
            f"{link.relative_to(REPO)} resolves to its own ancestor {target} — "
            "a self-containing tree that breaks any walker following symlinks"
        )


def test_no_package_is_needed_to_run_tcw():
    """Claude Code tells whoever installs the plugin that parts of it may not
    work when `package.json` lists packages it needs to run. The web app's are
    needed only to build it, and a release carries it built (TCW-266)."""
    package = _load(REPO / "package.json")
    assert not package.get("dependencies")
    assert "react" in package["devDependencies"]
