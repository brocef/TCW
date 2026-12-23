# Getting `tcw` on PATH

The plugin ships the skills; `tcw` is a Python package that has to be installed.
**Under Claude it installs itself:** a `SessionStart` hook runs
`scripts/session_bootstrap.sh`, which installs the published `tcw-cli`
distribution from PyPI with `pipx`, at the plugin's own version
(`pipx install --force tcw-cli==<the plugin's version>`), and reinstalls it when
a plugin update changes the plugin's version. The first install needs network —
there is no offline fallback — and the script is silent on success and on every
deliberate skip, so it says nothing most sessions. Codex and Pi do not run this
hook, so once the check below finds no `tcw`, run it yourself:

```sh
bash "<plugin>/scripts/session_bootstrap.sh" "<plugin>"
```

`<plugin>` is the plugin's root folder — the one holding `skills/` and `scripts/`,
three levels above the folder this file is in. The script's second argument, a file recording which
plugin version it last installed for, can be left off: you run the script only when
`tcw` is missing, and that file only saves a reinstall on a later run. The script
prints nothing when it succeeds or declines, so run `tcw --version` afterwards; if
there is still no `tcw`, follow the steps below.

**Check before reading further:**

```
tcw --version      # prints a version? → nothing to do. stop here.
```

If it does not:

1. `pipx install tcw-cli`. The distribution is `tcw-cli` because `tcw` on PyPI is
   an unrelated project; the command and the import package are both still `tcw`.
   Installing over an existing `pipx install tcw-cli` replaces it in place.
2. **No `pipx`?** `python3 -m pip install --user pipx && pipx ensurepath`, then
   (1). `python3 -m pip install --user tcw-cli` works too. Never `pip install`
   into a managed base interpreter. The bootstrap script stops rather than
   choosing here, on purpose: picking someone's Python environment is a judgment
   call that must not happen silently at session start.
3. **Behind the plugin?** `pipx install --force tcw-cli==<the plugin's version>`.
   Report it, don't treat it as breakage: the automatic install asks for the
   plugin's own version, but a `tcw` it did not install, or a release not on PyPI
   yet, can still leave the two apart. When they differ, the plugin's version
   check (`scripts/check_versions.sh`, run at session start under Claude and
   asked for by every skill elsewhere) prints both versions and the command that
   lines them up; follow that.

**Check who owns a `tcw` that is already on PATH before replacing it.** Read its
shebang for the interpreter that owns the install — never the `python3` on PATH,
which for a pipx or venv install is a different environment and will report no
such distribution. On Windows the `tcw` on PATH is `tcw.exe`, a launcher whose
first line is binary: the shebang is a `#!` line inside it, which
`grep -a -o '#![^[:cntrl:]]*' "$(command -v tcw)"` prints. If that interpreter reports `tcw-cli` as an editable install
(`direct_url.json` → `dir_info.editable`), it is a developer's `pip install -e`
checkout: say so and leave it alone. A non-Python shebang names no owner, so it
is not yours to replace either. `pipx install --force` over either one silently
destroys a working setup, and the bootstrap script declines for the same reason —
which is why it sometimes does nothing and prints nothing.

**A `tcw` that runs is not an install problem.** In particular, a `tcw work`
command reporting that the work store is declared in another repository _but
has not been provisioned here_ is a working install telling you the truth: the
project keeps its store in another repository and this machine has not
obtained it. Run the command the message names,
`tcw project provision --component work`. The same goes for a message that a
related project is not on this machine, or that a folder is a TCW 3.x project
to be moved over with `tcw migrate`. Each is `project.md`'s concern, not this
document's.

**Installing into a cloud environment** — a session that is thrown away, so
anything installed by hand is gone by the next one — is a session-start hook in
the user's own repository rather than anything this skill does. That hook does
nothing when `tcw` is already on PATH; otherwise it runs `pipx install tcw-cli`,
or, with no `pipx`, installs `tcw-cli` into the container's own Python. That is
acceptable only because the container is disposable and has no user environment
to damage. The hook exits 0 on every path, so a failed install never stops a
session from starting, and prints one line when the install failed.

TCW does not need Node.js, `tcw serve` included: the web app runs inside the
CLI's own Python process, and installed TCW already contains its prebuilt
browser assets. Node.js and pnpm are needed only by contributors rebuilding
those assets, and must not be added to install steps.
