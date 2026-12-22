# Making a plugin that needs TCW

This guide is for the author of a Claude Code plugin that uses TCW, for example
one whose skills run `tcw` or start TCW's skills. Claude Code can install TCW
together with your plugin, at a version you have tested. How that works for any
plugin is in Claude Code's own page on
[plugin dependencies](https://code.claude.com/docs/en/plugins/dependencies.md);
this guide says what is particular to TCW.

Codex and Pi are covered [at the end](#codex-and-pi).

## Contents

- [Declaring the dependency](#declaring-the-dependency)
- [What your users do](#what-your-users-do)
- [Which versions to accept](#which-versions-to-accept)
- [Using TCW from your plugin](#using-tcw-from-your-plugin)
- [Testing your plugin](#testing-your-plugin)
- [Codex and Pi](#codex-and-pi)

## Declaring the dependency

In your plugin's `.claude-plugin/plugin.json`, name TCW and the versions you
accept:

```json
{
    "name": "your-plugin",
    "version": "1.0.0",
    "dependencies": [
        { "name": "tcw", "marketplace": "tcw", "version": "~4.5.0" }
    ]
}
```

In the `.claude-plugin/marketplace.json` that lists your plugin, allow
dependencies from TCW's marketplace, which is also called `tcw`:

```json
"allowCrossMarketplaceDependenciesOn": ["tcw"]
```

Without that line, Claude Code does not install TCW for your users, and your
plugin does not load.

To add TCW to a plugin that people have already, note that updating it installs
the new dependency only in Claude Code 2.1.319 or later. Others install your
plugin again.

## What your users do

They need [`pipx`](https://pipx.pypa.io/), with which TCW installs its command.
They add TCW's marketplace once, before they install your plugin. Put both lines
in your own instructions:

```bash
claude plugin marketplace add brocef/TCW
claude plugin install your-plugin@your-marketplace
```

If the first line was left out, the install still says it succeeded, with a
warning, and your plugin does not load. `claude plugin list` shows the reason.

**A user who has TCW already**, at a version outside your range, is told so and
your plugin does not load. `claude plugin update tcw@tcw` moves TCW to the newest
version your range accepts, which can be an older one than they had.

## Which versions to accept

**Use `~4.5.0`**, with the version you tested. It accepts every 4.5 release, and
no 4.6. A TCW release that changes the second number may rename or remove a skill,
so a wider range such as `^4.5.0` can break a plugin that names one. After such a
release, try your plugin with it and publish a new version of yours with a new
range.

The range has to start at 4.5.0 or later. Claude Code finds a version by a tag in
TCW's repository, and earlier releases have none that it looks for.

If two of a user's plugins accept TCW versions that do not overlap, Claude Code
refuses to install the second one.

## Using TCW from your plugin

- **Skills** have the prefix `tcw:`, as in `tcw:work`. They are listed in
  [Using TCW from an AI harness](ai-harness.md#skills-and-agents).
- **The `tcw` command comes later than the skills.** TCW installs it when a session
  starts, so it is missing until the user starts a new session after the install,
  and that session needs network access. **Without `pipx` it is never installed,
  and nothing says so**; TCW's `setup` skill helps there.
- **Your own session-start hook cannot count on `tcw`** in that first session:
  Claude Code runs the plugins' hooks for one event at the same time. Check with
  `command -v tcw`, and say what to do when it is missing.
- **The command normally has the plugin's version.** TCW replaces a `tcw` that the
  user installed with `pipx`, by the plugin's version. It leaves alone a
  development checkout (`pip install -e`) and a `tcw` whose owner it cannot tell,
  and says in the session when the versions differ.
- **A machine normally has one `tcw`.** A range that keeps the plugin at 4.5 also
  keeps the command at 4.5, for everything the user does with TCW. That is a
  reason to widen your range soon after a new release.

## Testing your plugin

`claude plugin list` shows the version your range chose, followed by a part of the
commit's ID, such as `4.5.0-290881e8ed1e`, and why a plugin did not load.

To try your plugin with a local copy of TCW, load both for one session. The
range is not checked then, and Claude Code must be 2.1.242 or later:

```bash
claude --plugin-dir /path/to/TCW --plugin-dir /path/to/your-plugin
```

## Codex and Pi

The dependency above is a Claude Code feature. In Codex and Pi, ask your users to
install TCW themselves, as the [README](../../README.md#plugin) says, and to run
its `setup` skill, which installs the `tcw` command. To stay at one version of the
command there, they can install it with `pipx install tcw-cli==4.5.0`.
