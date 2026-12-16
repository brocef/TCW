#!/usr/bin/env python3
"""Refuse a Bash call that shortens a stage's instructions on their way in.

A Claude Code `PreToolUse` hook, matcher `Bash`, wired in `hooks/hooks.json`.
It reads the hook's JSON on standard input and refuses the call when a
pipeline sends `tcw work stage prompt`'s output into a command that shortens
or filters it (`head`, `sed`, `grep`, ...), at any distance down the
pipeline. Everything else is allowed by printing nothing and exiting 0:
saving the output to a file and reading that file, in parts if need be, is
the way to read a long stage, so a redirect or `tee` into a file is allowed,
and so is any later command on a file.

It fails open. Input it cannot read, a command it cannot split, and any
error of its own all allow the call, so a broken guard never blocks
unrelated work. Only the standard library is used, and a command that does
not mention `stage prompt` is allowed before anything else is imported.
"""

import json
import sys

# Commands that print only part of what they read.
FILTERS = frozenset({"head", "tail", "sed", "grep", "egrep", "fgrep", "rg", "awk",
                     "cut", "less", "more"})

REASON = ("A stage's instructions must be read whole: this command sends "
          "`tcw work stage prompt` into a command that shortens or filters "
          "it. Load the stage with the `stage-prompt` skill, or run the "
          "command on its own and read all of its output. If it is too long "
          "for one read, save it to a file and read the file in parts, to "
          "its last line.")

PIPES = ("|", "|&")

# Splitting a command takes time that grows with the square of its length,
# and the hook holds the call up while it runs. A command longer than this is
# allowed without being split: the guard fails open rather than stall.
LONGEST = 100_000
PUNCTUATION = "();<>|&\n"


def _without_here_documents(command: str) -> str:
    """The command with each here-document's body removed: the lines after a
    `<<WORD`, `<<'WORD'`, `<<"WORD"`, `<<\\WORD` or `<<-WORD` operator, up to
    the line `WORD`. A body is text handed to a command, never a command
    itself."""
    import re
    operator = re.compile(r"(?<!<)<<(-?)\s*\\?(['\"]?)([A-Za-z0-9_.-]+)\2")
    kept: list[str] = []
    pending: list[tuple[bool, str]] = []
    for line in command.split("\n"):
        if pending:
            tabs, word = pending[0]
            if (line.lstrip("\t") if tabs else line) == word:
                pending.pop(0)
            continue
        kept.append(line)
        pending = [(dash == "-", word) for dash, _, word in operator.findall(line)]
    return "\n".join(kept)


def _pipelines(command: str) -> list[list[list[str]]]:
    """Each pipeline in the command, as its simple commands' words. Text in
    quotes stays one word, so it is never read as a command."""
    import shlex
    lexer = shlex.shlex(command, posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace = " \t\r"        # a newline separates commands
    lexer.whitespace_split = True
    pipelines: list[list[list[str]]] = [[[]]]
    redirect_target = False
    for token in lexer:
        if token and all(ch in PUNCTUATION for ch in token):
            bare = token.replace("\n", "")
            if bare in PIPES:
                pipelines[-1].append([])
            elif bare and set(bare) <= set("<>&") and set(bare) & set("<>"):
                redirect_target = True
            else:
                pipelines.append([[]])
            continue
        if redirect_target:
            redirect_target = False
            continue
        pipelines[-1][-1].append(token)
    return pipelines


def _name(word: str) -> str:
    return word.rsplit("/", 1)[-1]


def _command_words(words: list[str]) -> list[str]:
    """The words from the command word on, past any `NAME=value` before it."""
    import re
    index = 0
    while index < len(words) and re.match(r"[A-Za-z_][A-Za-z0-9_]*=", words[index]):
        index += 1
    return words[index:]


def _runs_stage_prompt(words: list[str]) -> bool:
    words = _command_words(words)
    if not words:
        return False
    name = _name(words[0])
    if name == "tcw":
        rest = words[1:]
    elif name.startswith("python") and words[1:3] == ["-m", "tcw"]:
        rest = words[3:]
    else:
        return False
    while rest and rest[0] == "-C":
        rest = rest[2:]
    while rest and rest[0].startswith("-C"):
        rest = rest[1:]
    return rest[:3] == ["work", "stage", "prompt"]


def _filters(words: list[str]) -> bool:
    words = _command_words(words)
    return bool(words) and _name(words[0]) in FILTERS


def shortens(command: str) -> bool:
    """Whether a pipeline in `command` sends a stage prompt into a filter."""
    for pipeline in _pipelines(_without_here_documents(command)):
        for position, words in enumerate(pipeline):
            if _runs_stage_prompt(words) and any(
                    _filters(later) for later in pipeline[position + 1:]):
                return True
    return False


def main() -> int:
    try:
        call = json.loads(sys.stdin.read())
        if not isinstance(call, dict) or call.get("tool_name") != "Bash":
            return 0
        command = (call.get("tool_input") or {}).get("command")
        if not isinstance(command, str) or "stage prompt" not in command:
            return 0
        if len(command) > LONGEST:
            return 0
        if shortens(command):
            print(json.dumps({"hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": REASON}}))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
