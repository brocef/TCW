"""Where a declared repository is realized on this machine.

**Filesystem-adapter detail, not part of the storage-neutral model.** It lives in
its own module because two adapter modules need it and one of them may not import
the other: `fs.py` imports `project.py`, so anything both use has to sit beneath
both. `base.py` would be the wrong home for the opposite reason — it is the
storage-neutral interface, and a cache directory is exactly the kind of
filesystem particular it deliberately keeps out.
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

from tcw.store.base import RepositoryDeclaration, StoreDeclarationError
from tcw.output import path_text


def normalized_url(url: str) -> str:
    """A canonical form of `url`, for asking whether two declarations name the
    **same repository**.

    Identity, not display, and the distinction is load-bearing. `_cache_key`
    below does similar-looking text handling, but only for the *readable* half
    of a directory name: the half that decides which directory a store lands in
    is a digest of the raw url. So it deliberately keeps two spellings of one
    repository apart, which is the opposite of what this answers. The two must
    not be folded into one helper — routing that digest through here would
    rename every provisioned directory on every machine at once, silently, and
    orphan every store already in the cache.

    Handles the spellings one workspace actually mixes, because the two sides of
    a connection are written by different people at different times: a trailing
    slash, a `.git` suffix, and `git@host:owner/repo` against
    `https://host/owner/repo`. A local filesystem path round-trips unchanged,
    which the tests rely on — they use real repositories in a temporary
    directory as remotes.

    The host is lowercased because hostnames are case-insensitive. The path is
    not, because whether a forge treats `Owner/Repo` and `owner/repo` as one
    thing varies, and merging them here would be this function claiming to know.
    A port is kept as though it were a path segment: two spellings carrying the
    same port still match each other, which is all identity needs, and dropping
    it could merge two genuinely different hosts.
    """
    cleaned = url.strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    cleaned = re.sub(r"^[A-Za-z][A-Za-z0-9+.-]*://", "", cleaned)
    cleaned = cleaned.rpartition("@")[2]           # drop any `git@` user part
    host, slash, rest = cleaned.partition("/")
    if ":" in host:                                # scp-style `host:owner/repo`
        host, _, prefix = host.partition(":")
        rest = f"{prefix}/{rest}" if slash else prefix
    return f"{host.lower()}/{rest}"


def _cache_root() -> Path:
    """Where working copies land when a declaration names no `checkout`.

    XDG, so it is outside every checkout and survives between sessions on one
    machine. Read from the environment on each call rather than at import: a
    test — and a user's shell — may set it after this module loads.
    """
    base = os.environ.get("XDG_CACHE_HOME") or "~/.cache"
    return Path(base).expanduser() / "tcw" / "stores"


def _cache_key(declaration: RepositoryDeclaration) -> str:
    """A directory name for one (url, ref) pair: readable, then unambiguous.

    The readable half is the tail of the URL, so a user browsing the cache can
    tell whose repository a directory holds. The hash is what actually keeps two
    declarations apart, because the readable half is lossy by design.

    Keyed on url *and* ref: two projects naming the same repository at the same
    ref should share one working copy, and two refs of it must not fight over
    one checkout.
    """
    cleaned = declaration.url.strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    tokens = [token.rpartition("@")[2]                 # drop any `git@` user part
              for token in re.split(r"[/:]", cleaned) if token]
    slug = "-".join(re.sub(r"[^A-Za-z0-9._-]+", "-", token).strip("-.")
                    for token in tokens[-3:])
    slug = (slug.strip("-").lower() or "store")[:60]
    digest = hashlib.sha256(
        f"{declaration.url}\n{declaration.ref or ''}".encode("utf-8")).hexdigest()[:12]
    return f"{slug}-{digest}"


def checkout_root(project_root: Path, declaration: RepositoryDeclaration) -> Path:
    """The working copy's root for `declaration` — the declared `checkout`, or a
    per-machine cache directory. `~` expands; a relative path is the project's.

    A `~name` that names no user is a *declaration* error, not a crash.
    `Path.expanduser()` raises `RuntimeError` for it — not `ValueError`, not
    `OSError` — and this runs during `_load_graph`, on every command, for every
    connected project that declares a repository. So a single unresolvable `~`
    anywhere in the graph put a raw traceback out of `tcw validate` and
    `tcw work list`, and the `except Exception` guards elsewhere turned it into
    a silently dropped project and a re-clone of projects the checkout already had.
    """
    if declaration.checkout:
        try:
            value = Path(declaration.checkout).expanduser()
        except RuntimeError as error:
            raise StoreDeclarationError(
                f"repository.checkout '{path_text(declaration.checkout)}' cannot be "
                f"resolved: {error}") from None
        return value if value.is_absolute() else (project_root / value)
    return _cache_root() / _cache_key(declaration)


def provisioned_root(project_root: Path, declaration: RepositoryDeclaration) -> Path:
    """Where a provisioned *thing* — a store or a whole project — would live.

    `provisioned_store_root` is this function under the name its callers already
    use. A project is the same computation with `declaration.path` naming the project's
    directory within the repository rather than the store's, which is why there
    is one function and not two that could drift.
    """
    root = checkout_root(project_root, declaration)
    return (root / declaration.path) if declaration.path else root
