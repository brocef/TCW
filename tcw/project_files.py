"""A TCW project's own files, and the rules every `tcw-*.yaml` file follows
(TCW-106).

A project is a folder holding `.tcw/tcw-config.yaml`; the folder holding
`.tcw/` is the project root, and every path in the configuration is read from
there, not from `.tcw/`. A TCW 3.x project instead has `tcw-config.yaml` at
its root, and is recognised only to be refused.

Every `tcw-*.yaml` file records, in `tcw-version`, the version of the TCW that
created it or last migrated it, so a reader knows which format it follows.
`version_problem` is the one check every reader calls.

Every configuration key, like a project ID, is lowercase letters and digits
joined by single hyphens, so that every key has one environment-variable name
(TCW-99 design, "Personal overrides and environment variables").

This is the deployment layer of the TCW-99 design: how a folder of files is
recognised as a project. It imports nothing from `tcw` but the version, and
the YAML reader when it reads a root `tcw-config.yaml`, so every module can
use it.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Iterator

from tcw import __version__
from tcw.output import path_text

TCW_FOLDER = ".tcw"
CONFIG_NAME = "tcw-config.yaml"
LOCAL_CONFIG_NAME = "tcw-config.local.yaml"
#: Relative to a project root: `root / SENTINEL` is the configuration file.
SENTINEL = f"{TCW_FOLDER}/{CONFIG_NAME}"
LOCAL_SENTINEL = f"{TCW_FOLDER}/{LOCAL_CONFIG_NAME}"
#: Where a TCW 3.x project keeps its configuration, at its root.
LEGACY_SENTINEL = CONFIG_NAME
#: Where other projects are, by ID (TCW-107 Design 1): shared, and personal
#: to this machine. Both optional.
MANIFEST_NAME = "tcw-manifest.yaml"
LOCAL_MANIFEST_NAME = "tcw-manifest.local.yaml"
MANIFEST = f"{TCW_FOLDER}/{MANIFEST_NAME}"
LOCAL_MANIFEST = f"{TCW_FOLDER}/{LOCAL_MANIFEST_NAME}"

#: Set to `1`, a run reads no personal file (TCW-72; TCW-107 Design 1.10).
SKIP_VARIABLE = "TCW_NO_PERSONAL_CONFIG"

VERSION_KEY = "tcw-version"
_VERSION = re.compile(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?")

KEY_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_KEY_RULE = "lowercase letters and digits joined by single hyphens"
#: Keys renamed to follow the rule, and what to write instead.
_RENAMED_KEYS = {"not_tags": "not-tags"}

V4 = "4"
V3 = "3"
#: A root `tcw-config.yaml` that cannot be read or parsed (TCW-171 Design 4).
UNREADABLE = "unreadable"

PROJECT_ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RESERVED_PROJECT_IDS = {"t", "c", "w", "local"}


def validate_project_id(project_id: str) -> str:
    value = (project_id or "").strip()
    if not PROJECT_ID_PATTERN.fullmatch(value):
        raise ValueError(
            "project ID must match ^[a-z0-9]+(?:-[a-z0-9]+)*$"
        )
    if value in RESERVED_PROJECT_IDS:
        raise ValueError(f"project ID is reserved: {value}")
    return value


def personal_files_skipped() -> bool:
    """Whether this run reads no personal file: `TCW_NO_PERSONAL_CONFIG` set
    to anything but the empty text. Only `1` is valid; the configuration
    reader reports any other value as a problem, and the files are skipped for
    it too, so the readers of personal files never disagree."""
    return os.environ.get(SKIP_VARIABLE, "") != ""


def config_path(root: Path) -> Path:
    return Path(root) / SENTINEL


def local_config_path(root: Path) -> Path:
    return Path(root) / LOCAL_SENTINEL


def root_of(path: Path) -> Path:
    """The project root for a path to a file in its `.tcw/` folder."""
    return Path(path).parent.parent


def is_legacy_mapping(raw: Any) -> bool:
    """Whether a parsed root `tcw-config.yaml` is a TCW 3.x configuration: a
    mapping whose `id` is a non-empty string (TCW-171 Design 1). TCW 3.x
    refused a configuration without an `id`, so a file without one was never
    a project any TCW could run; it is another tool's file. The `id` is not
    checked against the naming rule: a 3.x project with a badly spelled ID is
    still one, to be migrated."""
    return isinstance(raw, dict) and isinstance(raw.get("id"), str) \
        and raw["id"].strip() != ""


def read_legacy_config(folder: Path) -> tuple[str, str]:
    """What `folder`'s root `tcw-config.yaml` is, and why: `("legacy", "")`
    for a TCW 3.x configuration (`is_legacy_mapping`); `("other", "")` for a
    file that parses but is not one (another tool's file); `("unreadable",
    reason)` for one that cannot be read, is not UTF-8 or is not valid YAML;
    `("absent", "")` for no such file, or a folder named `.tcw`, which is a
    4.0 project's own folder and never a 3.x project.

    This is the one test of "is this folder a 3.x project" (TCW-171): every
    place that asks it calls this or `legacy_config`, except `tcw migrate`'s
    own reading of related projects, which copies 3.x's."""
    folder = Path(folder)
    if folder.name == TCW_FOLDER:
        return "absent", ""
    path = folder / LEGACY_SENTINEL
    try:
        if not path.is_file():
            return "absent", ""
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return "unreadable", str(error)
    import yaml
    from tcw.store.yaml_source import UniqueKeyLoader, load
    try:
        raw = load(text, path, UniqueKeyLoader)
    except yaml.YAMLError as error:
        return "unreadable", f"invalid YAML: {error}"
    return ("legacy", "") if is_legacy_mapping(raw) else ("other", "")


def legacy_config(folder: Path) -> bool:
    """Whether `folder` holds a TCW 3.x configuration at its root
    (`read_legacy_config`); anything else there is as if no file were."""
    return read_legacy_config(folder)[0] == "legacy"


def project_kind(folder: Path, *, any_root_file: bool = False) -> str | None:
    """Which project `folder` itself declares: `V4` for `.tcw/tcw-config.yaml`,
    `V3` for only a root TCW 3.x configuration (`legacy_config`),
    `UNREADABLE` for only a root `tcw-config.yaml` that cannot be read or
    parsed, else None.

    `any_root_file` keeps the test 3.x itself used, any root
    `tcw-config.yaml` whatever it holds, as `V3`: `tcw migrate` passes it.

    A folder named `.tcw` is never a 3.x project: it is a 4.0 project's own
    folder, holding its `tcw-config.yaml`."""
    folder = Path(folder)
    if (folder / SENTINEL).is_file():
        return V4
    if any_root_file:
        return V3 if folder.name != TCW_FOLDER \
            and (folder / LEGACY_SENTINEL).is_file() else None
    return {"legacy": V3, "unreadable": UNREADABLE}.get(read_legacy_config(folder)[0])


def declares_project(folder: Path, *, any_root_file: bool = False) -> bool:
    """Whether `folder` declares a project of any version (`project_kind`); a
    root file that cannot be read does not say so. With `any_root_file` a root
    file answers before anything in `.tcw/` is read, which may be closed to
    this user."""
    folder = Path(folder)
    if any_root_file and folder.name != TCW_FOLDER and (folder / LEGACY_SENTINEL).is_file():
        return True
    return project_kind(folder, any_root_file=any_root_file) in (V4, V3)


def find_marker(start: Path | None = None, *,
                any_root_file: bool = False) -> tuple[Path, str] | None:
    """The nearest folder, `start` included, that marks a project, and which
    kind (`project_kind`). None when no folder up to the filesystem root
    does.

    A root file that parses but is not a 3.x configuration is another tool's,
    and the walk goes on past it. One that cannot be read stops the walk: it
    may be a damaged 3.x project, and passing it to reach an enclosing 4.0
    project would act on the wrong one (TCW-171 Design 4).

    With `any_root_file`, `tcw migrate` run in a folder whose file has no
    `id` reports that, rather than migrating an enclosing project.

    From a project's own `.tcw/` folder the walk goes on to its parent.
    `start` is resolved first, so a symlinked folder walks the real path.
    """
    d = (start or Path.cwd()).resolve()
    while True:
        kind = project_kind(d, any_root_file=any_root_file)
        if kind is not None:
            return d, kind
        if d == d.parent:
            return None
        d = d.parent


def unreadable_message(folder: Path) -> str:
    """The refusal for a working folder whose root `tcw-config.yaml` cannot be
    read (TCW-171 Design 4), naming the file and why."""
    path = Path(folder) / LEGACY_SENTINEL
    return (f"{path_text(path)} cannot be read; repair it, or remove it if it is not a TCW "
            f"configuration: {read_legacy_config(folder)[1]}")


#: What a 3.x project is, and what to do, after the words naming it.
# "no .tcw/tcw-config.yaml" rather than "no .tcw/ folder": a run of
# `tcw migrate` that stopped before writing that file leaves `.tcw/` holding
# its progress record, and the project is still read as 3.x (TCW-159).
LEGACY_PROJECT = (f"a TCW 3.x project ({LEGACY_SENTINEL} at its root, no "
                  f"{SENTINEL}); run 'tcw migrate' in it to move it to TCW 4")


def legacy_message(folder: Path) -> str:
    """Design 4.1's refusal, naming the 3.x project's folder. A problem
    already printed after the folder says only `is <LEGACY_PROJECT>`."""
    return f"{path_text(folder)} is {LEGACY_PROJECT}"


# ---------------------------------------------------------------------------
# The version every `tcw-*.yaml` file records


def version_line() -> str:
    """The line TCW writes first in every `tcw-*.yaml` file it creates."""
    return f"{VERSION_KEY}: {__version__}\n"


def _pair(version: str) -> tuple[int, int]:
    major, minor, *_ = version.split(".")
    return int(major), int(minor)


def version_problem(mapping: Any, *, state: bool = False) -> str | None:
    """What is wrong with the `tcw-version` of a file read as `mapping`, or
    None when this TCW reads its format. The first that applies of: missing
    (read as a 3.x file), not a version written as text, older than 4, and
    newer than this TCW (major and minor compared as a pair; the patch number
    never changes a format). `state` is for an object's state file, whose
    4.0 name 3.x never wrote (its state files had other names): a missing
    version there is only the line to add, since `tcw migrate` converts
    nothing in it."""
    if not isinstance(mapping, dict) or VERSION_KEY not in mapping:
        add = f"has no {VERSION_KEY}: add '{version_line().strip()}' as its first line"
        return add if state else (f"{add}, or, for a TCW 3.x file, run 'tcw migrate' "
                                  f"in this project")
    value = mapping[VERSION_KEY]
    if not isinstance(value, str) or not _VERSION.fullmatch(value):
        return f"{VERSION_KEY} must be a TCW version written as text, such as '{__version__}'"
    major, minor = _pair(value)
    if major < 4:
        return (f"{VERSION_KEY} {value} is in the format of TCW {major}.{minor}; run "
                f"'tcw migrate' in this project")
    if (major, minor) > _pair(__version__):
        return (f"was written by TCW {major}.{minor} ({VERSION_KEY} {value}), newer "
                f"than this TCW ({__version__}); upgrade TCW")
    return None


def is_newer(mapping: Any) -> bool:
    """Whether `mapping`'s `tcw-version` is of a TCW newer than this one,
    the one of `version_problem`'s reasons that only an upgrade mends."""
    value = mapping.get(VERSION_KEY) if isinstance(mapping, dict) else None
    return isinstance(value, str) and _VERSION.fullmatch(value) is not None \
        and _pair(value) > _pair(__version__)


def without_version(mapping: dict) -> dict:
    """`mapping` without its `tcw-version`: file information, not
    configuration, so it is never merged or shown."""
    return {k: v for k, v in mapping.items() if k != VERSION_KEY}


# ---------------------------------------------------------------------------
# The naming rule


def follows_naming_rule(key: Any) -> bool:
    """Whether `key` is text that follows the naming rule. A key that does not
    is reported by `key_problems`, the check every file gets before it is
    merged, so a section's own unknown-key check skips it: one mistake, one
    error."""
    return isinstance(key, str) and KEY_PATTERN.fullmatch(key) is not None


def key_problems(value: Any, path: tuple = ()) -> list[tuple[tuple, str]]:
    """Every mapping key under `value` that breaks the naming rule, with its
    key path, list entries included. Values are not checked."""
    return list(_key_problems(value, path))


def _key_problems(value: Any, path: tuple) -> Iterator[tuple[tuple, str]]:
    if isinstance(value, dict):
        for key, inner in value.items():
            here = (*path, key)
            if not isinstance(key, str):
                yield here, f"key {key!r} must be text: {_KEY_RULE}"
            elif not KEY_PATTERN.fullmatch(key):
                message = f"key '{key}' must be {_KEY_RULE}"
                if key in _RENAMED_KEYS:
                    message += f"; write '{_RENAMED_KEYS[key]}'"
                yield here, message
            yield from _key_problems(inner, here)
    elif isinstance(value, list):
        for i, entry in enumerate(value):
            yield from _key_problems(entry, (*path, i))
