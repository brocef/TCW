#!/bin/sh
# Start the stage prompt guard (stage_prompt_guard.py) with a Python that works.
#
# A Claude Code `PreToolUse` hook on Bash, wired in `hooks/hooks.json`. The
# Python script is not run by its own first line, because on Windows `python3`
# is often a stand-in that only prints "Python was not found" and exits 49;
# Claude Code reports that as a hook error that blocks nothing, so the guard
# would silently do nothing. This wrapper tries, in order, the Python that runs
# the installed `tcw`, then `python3`, `python` and `py`, and uses the first
# one that can run an empty program.
#
# It runs before every Bash call, so a call whose input does not mention
# `stage prompt` is allowed here, without starting Python at all. Every
# failure ends in exit 0 with no output: the guard itself never blocks a call.

input=$(cat) || exit 0
case $input in
    *"stage prompt"*) ;;
    *) exit 0 ;;
esac

here=$(dirname "$0") || exit 0
guard="$here/stage_prompt_guard.py"
[ -f "$guard" ] || exit 0

# The Python named on the first line of the installed `tcw`, when that line is
# an absolute path to a Python.
tcw_python() {
    app=$(command -v tcw 2>/dev/null) || return 1
    IFS= read -r line <"$app" 2>/dev/null || return 1
    line=${line#\#!}
    line=${line%% *}
    case $line in
        /*/python | /*/python[0-9.]* | [A-Za-z]:*python*) printf '%s\n' "$line" ;;
        *) return 1 ;;
    esac
}

for cand in "$(tcw_python)" python3 python py; do
    [ -n "$cand" ] || continue
    command -v "$cand" >/dev/null 2>&1 || continue
    "$cand" -c '' >/dev/null 2>&1 </dev/null || continue
    printf '%s' "$input" | "$cand" "$guard" 2>/dev/null
    exit 0
done
exit 0
