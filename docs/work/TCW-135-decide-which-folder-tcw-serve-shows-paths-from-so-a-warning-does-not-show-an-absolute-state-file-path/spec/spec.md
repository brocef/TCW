# Spec — tcw serve shows paths from the served project's folder

## Capability changes

Changed: `tcw.capabilities/web`.

## Problem

`shown()` (`tcw/output.py:34`) gives the path a message prints: relative to the current folder when the file is inside it, and absolute otherwise. For a command that is right, since the person can use the path as printed. `tcw serve` may be started in any folder of a project, and its messages reach a browser page, which has no current folder. Started in `src/`, it shows `/Users/someone/project/docs/work/…/tcw-work-item.yaml` in a page's warning; started in the project's own folder, `docs/work/…`. The recorded-reference note of the Jira backend (`tcw/work/jira/backend.py`, `_recorded_note`) is one such message. Every message made with `shown()` or `_shown()` is another.

## Goals

- What a page shows does not depend on the folder the server was started in.

## Non-goals

- The commands. Their paths stay relative to the current folder.
- A file outside the project, such as a store kept in another repository. It stays absolute, since no shorter form says where it is.

## Design

**D1.** While `tcw serve` answers a request, `shown()` prints paths relative to the served project's folder. The folder is held for the thread that answers, since the server answers each request in a thread of its own, and what was there before is put back when the answer is done, whatever happens.

**D2.** Only the printed form changes. A relative path given to `shown()` is still read from the current folder, and the process never changes its folder.

**D3.** The lines the server prints in its terminal during a request, such as `wrote docs/work/…`, take the same form. In a terminal opened in a subfolder they would then point nowhere, so a server started anywhere but in the project's own folder says once, on standard error, `serving <folder>; paths are shown from there`.

## Abstraction litmus test

No new operation. How a path is printed is not part of the model.

## Use cases

- **UC-3** (several projects in one repository): the usual reason to start the server in a subfolder is a person who works in one.
- **UC-4** (work stores in a planning repository): the store is outside the project, so its paths stay absolute.
- **S-3** (files or Jira): both backends print through `shown()`.
- **S-12** (operating system): the paths are printed with `/` on Windows as elsewhere.

The checklist: nothing is read or written differently.

## Acceptance criteria

1. With the server's current folder a subfolder of the project, a write whose answer carries a warning that names a file inside the project gives it as `docs/…`, and the answer holds no absolute path.
2. The same request with the server started in the project's folder gives the same answer.
3. A command run in the subfolder prints what it does today.
4. After a request, and after one that failed, `shown()` in that thread is relative to the current folder again. Two requests answered at the same time for two projects each use their own.
5. A file outside the project is absolute.
6. A server started in a subfolder prints D3's line on standard error, and one started in the project's folder does not. Standard output holds the address alone in both.

## Risks

- A line copied from the server's terminal into another terminal in the subfolder does not resolve there. D3's line says where it does.
