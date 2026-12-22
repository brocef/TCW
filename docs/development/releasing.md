# Releasing TCW

How this repository publishes itself. Not needed to _use_ TCW.

Releases publish themselves. `scripts/cut_version.py` bumps every
version-bearing file, combines the entry files waiting in
`docs/changelogs/upcoming/` and `docs/release-notes/upcoming/` into that
version's changelog and release notes, commits, and tags the commit; pushing the `v` tag is what ships it:

```sh
python scripts/cut_version.py <patch|minor|major|X.Y.Z>
python scripts/cut_version.py --check
git push --atomic origin main vX.Y.Z tcw--vX.Y.Z
```

The commit gets two tags. `vX.Y.Z` starts the release. `tcw--vX.Y.Z` is the one
Claude Code looks for when another plugin asks for a range of TCW versions
([its rule](https://code.claude.com/docs/en/plugins/dependencies.md#create-a-release-tag));
versions before 4.5.0 have none. Push both by name, as the cut's last line says,
and not with `--tags`: GitHub starts no workflow when more than three tags arrive
at once, so two releases pushed together that way would not be published, with no
error.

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

**Adding work to a version that was cut and not pushed.** Merge the new entries
into that version's two documents, commit, and move both tags to the new commit:

```sh
git tag -f vX.Y.Z && git tag -f tcw--vX.Y.Z
```

First make sure that `origin` has neither tag: a published tag never moves. The
`documentation-sync` skill has the steps in full, under "Folding into an unpushed
version".

Do not push `main` between the cut and the release. Claude Code installs the
plugin from `main`, so users would get a plugin whose `tcw-cli` is not on PyPI yet.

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
