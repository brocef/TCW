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
# On a Mac, `/usr/bin/python3` is not a Python but one of the small programs
# that sit beside `xcode-select` and run the tool of the same name inside the
# active developer tools (Xcode or the Command Line Tools). Where there are
# none, running it can open a dialog offering to install them. So a Python in
# the same folder as `xcode-select` is tried only when the developer folder
# `xcode-select -p` names holds a `python3`. That command does not check that
# the folder exists, so the folder itself is looked at. Elsewhere there is no
# `xcode-select`, and the check costs one shell built-in.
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

# Succeeds for Apple's stand-in `python3` when no developer tools hold a Python
# for it to run: a candidate in `xcode-select`'s folder.
apple_stand_in_without_python() {
    selector=$(command -v xcode-select 2>/dev/null) || return 1
    case $selector in /*) ;; *) return 1 ;; esac
    [ "${1%/*}" = "${selector%/*}" ] || return 1
    dev=$("$selector" -p 2>/dev/null </dev/null) || return 0
    [ -n "$dev" ] || return 0
    [ -x "$dev/usr/bin/python3" ] && return 1
    [ -x "$dev/Contents/Developer/usr/bin/python3" ] && return 1
    return 0
}

for cand in "$(tcw_python)" python3 python py; do
    [ -n "$cand" ] || continue
    path=$(command -v "$cand" 2>/dev/null) || continue
    apple_stand_in_without_python "$path" && continue
    "$cand" -c '' >/dev/null 2>&1 </dev/null || continue
    printf '%s' "$input" | "$cand" "$guard" 2>/dev/null
    exit 0
done
exit 0
