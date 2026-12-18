# Releasing TCW

How this repository publishes itself. Not needed to _use_ TCW.

Releases publish themselves. `scripts/cut_version.py` bumps every
version-bearing file, combines the entry files waiting in
`docs/changelogs/upcoming/` and `docs/release-notes/upcoming/` into that
version's changelog and release notes, commits, and tags; pushing that tag is what ships it:

```sh
python scripts/cut_version.py <patch|minor|major|X.Y.Z>
python scripts/cut_version.py --check
git push origin main --tags
```

`--check` changes nothing. It says whether the last finished CI run on `main`
failed, and which of the newest ten pushed version tags PyPI does not have, with
"not checked" and the reason when it cannot ask (it needs `gh`, signed in, and a
network). Run it whenever you are asked to push a release: a failing suite stops
the upload, and nothing else reports it. A cut prints the same notices first and
goes on, since a release may be meant to go out anyway.

When the version files already hold the version to release, as on a major
version's branch whose files record the version its code writes, cut it by
naming it: `python scripts/cut_version.py X.Y.Z`. The script then leaves the
five version files alone, combines the entries, commits and tags. While the
current version has no tag yet, `patch`, `minor` and `major` are refused,
because they would skip that untagged version; naming a version that is
already tagged is refused too.

The `v*` tag triggers `.github/workflows/release.yml`, which runs the full test
suite, checks that the tag matches the version in `pyproject.toml`, builds, and
uploads to PyPI. There is no API token — PyPI mints a short-lived credential
from GitHub's OIDC claim ("Trusted Publishing"), which is why the workflow
declares `id-token: write` and `environment: pypi`.

Two things are configured once, outside the repo, and must match the workflow
exactly or the upload fails authentication:

| Where                            | Setting                                                                                         |
| -------------------------------- | ----------------------------------------------------------------------------------------------- |
| pypi.org → Publishing            | project `tcw-cli`, owner `brocef`, repository `TCW`, workflow `release.yml`, environment `pypi` |
| GitHub → Settings → Environments | an environment named `pypi`                                                                     |

**A version can only be uploaded to PyPI once.** If the workflow fails _after_ a
successful upload, that version number is spent — recover with a patch bump, not
by re-running the job.
