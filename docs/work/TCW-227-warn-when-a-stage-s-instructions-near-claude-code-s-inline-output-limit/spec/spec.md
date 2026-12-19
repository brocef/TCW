# Spec — Warn when a stage's instructions near Claude Code's inline output limit

## Capability changes

Changed: `work/run-a-lifecycle-stage`.

## Problem

`tcw work stage prompt` prints a stage's whole text (`_stage_prompt`, `tcw/work/cli.py`). A harness that shows a command's output shortens it beyond a limit, and the agent then works from a part. Measured or read on 2026-12-19:

| Harness                    | Limit                    | Where it was read                                             |
| -------------------------- | ------------------------ | ------------------------------------------------------------- |
| Claude Code                | about 30,000 characters, then a file and a preview of 2,000 | its documentation; TCW-209 saw 29,028 arrive whole and 37,380 not |
| Codex 0.178.0              | 10,000 tokens, about 40,000 characters of English | the `truncation_policy` of each model in its own model list   |
| Pi                         | 50 KB or 2,000 lines     | `truncate.js` of the installed program                        |

The longest stage text of this repository is `implement`, 20,769 bytes. A project that binds more text can pass the limit, and nothing says so.

## Goals

Whoever reads a stage learns before the text that it may not arrive whole, and what to do.

## Non-goals

- Reading the harness's own setting. `bashOutputMaxChars` can raise Claude Code's limit, and `tcw` does not know which harness runs it.
- Splitting a stage, or shortening one.
- Procedures. They are read the same way, but none is near the limit, and none is as long as a stage.

## Design

1. When the text that is printed has more than 28,000 characters, one line on standard error comes before it:

    > `note: these instructions are <n> characters long, and Claude Code shows a command's output whole only up to about 30,000. If you see only part of them, save the output to a file and read that to its end.`

   The limit is below Claude Code's by what may be printed beside the text. It is printed first because a preview shows the start: the two stage skills send standard error into the same output.
2. Standard output is unchanged. `--no-exec` prints bindings, not instructions, and gives no line.
3. The paragraph of the skills that the request quotes is gone since TCW-228. Their fallback says not to shorten the output, which stays true; the new line covers a harness that does.

## Abstraction litmus test

No storage operation is added or changed: the line is about text already composed.

## Use cases

- **S-2:** the line is the same in each harness, and names the one with the lowest limit.
- **UC-1 to UC-5:** a project with its own long text is who sees it.

## Acceptance criteria

1. A stage text of more than 28,000 characters gives the line, once, on standard error, before the text. Its number is the length of what is printed.
2. One of 28,000 or fewer gives none.
3. Standard output is the same to the byte with and without the line.
4. With `--no-exec`: no line.

## Risks

- A fixed number may be wrong for a person who raised the limit. The line says "if you see only part".
