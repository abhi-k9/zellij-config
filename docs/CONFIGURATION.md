# Configuration reference

[Home](../README.md) · [Config paths](#config-directory-selection) ·
[Layouts](#layouts-and-themes) · [Plugins](#plugins-and-permissions) ·
[Update notices](#update-notices) · [Recovery](#recovery-and-backups)

For installation and everyday use, start with [setup](INSTALL.md) or
[working in a session](QUICK_START.md). This reference explains how `zj`
selects files, verifies plugins and prepares a session.

## Config directory selection

Run **`zj doctor`** to see the executable,
source config, layout directories and plugin cache. It starts no session and
downloads nothing. To inspect a specific checkout, run the command from its root.

| Shell | Check this checkout |
| --- | --- |
| Bash, zsh or fish | `./launcher/zj doctor --config ./config.kdl --config-dir .` |
| PowerShell or Command Prompt | `.\launcher\zj.cmd doctor --config .\config.kdl --config-dir .` |

- [ ] Check that **Source config** ends in this checkout’s `config.kdl`
  and **Layout source directory** points to its `layouts/` folder.
- [ ] Run `zj doctor` without selectors from a project directory. If the
  source paths differ, use the order below to identify which setting wins.

The launcher uses the first applicable file selector below. For repeated
command-line options, the last occurrence of each selector wins.

| Priority | Source config |
| --- | --- |
| 1 | `--config FILE` or `-c FILE` |
| 2 | `ZELLIJ_CONFIG_FILE` |
| 3 | `config.kdl` in `--config-dir DIRECTORY` |
| 4 | `config.kdl` in `ZELLIJ_CONFIG_DIR` |
| 5 | `config.kdl` in the platform directory |

### Platform directories

| Platform | Directory when no override is set |
| --- | --- |
| Linux and WSL | Existing `~/.config/zellij` first, then `$XDG_CONFIG_HOME/zellij` if set. Otherwise `~/.config/zellij`. |
| macOS | Existing `~/.config/zellij` first, then an existing `~/Library/Application Support/org.Zellij-Contributors.Zellij`. Fresh installs use `~/.config/zellij`. |
| Native Windows | `%APPDATA%\Zellij\config` |

The location of the launcher itself never selects the config. Setup and
`configure` target a **directory**. They use `--config-dir`, then
`ZELLIJ_CONFIG_DIR`, then the platform directory. They ignore `ZELLIJ_CONFIG_FILE`.

### File and directory overrides

- **File** — `ZELLIJ_CONFIG_FILE` still wins over `--config-dir`. Pass both
  options as in the table above to test a checkout independently.
- **Resources** — For this configuration `zj` looks for layouts and
  themes under `--config-dir`, then `ZELLIJ_CONFIG_DIR`, then the selected
  config file’s parent. Active `layout_dir` and `theme_dir` in KDL can
  override those locations. Resolve relative paths from your working
  directory. Use the same working directory for `configure` and launch.
- **Argument order** — Put root selectors before subcommands. In
  `zj --config-dir /path/to/config attach -c project`, the second option
  means `attach --create`. At the root, `-c` selects the config file.
  Arguments after `--` pass through to the command.

## Inspect your installation

Start with `zj doctor`. Use these commands outside or inside a session.
They use the same selection rules as **a fresh launch** for preferences,
layout files, resource directories and managed plugins. A running session
keeps its existing settings.

| Command | What it checks |
| --- | --- |
| `zj doctor` | Executable identity and version, other copies on PATH, network settings, native parsing of the source config and selected layout, and local managed plugin integrity when needed |
| `zj doctor -n zjstatus` | The optional layout and its cache or bundle, without installing the plugin or requesting permissions |
| `zj doctor --verbose` | Also show helper and Python paths and counts of cached files if the runtime directory exists |
| `zj layouts` | The selected layout and local KDL files. Swap companions are omitted. Built-ins such as `compact` may be available even if absent here. |
| `zj config` | A summary of selected startup settings and local overrides. Raw KDL, environment blocks and plugin commands are omitted. |

All three inspection commands accept `--config FILE`, `--config-dir DIR`
and `--json`. For example, in PowerShell run
`zj doctor --json | ConvertFrom-Json`. The result has a Boolean `ok`
and a `checks` list with `name`, `value` and `level`. Paths can contain
personal information. Review them before sharing a report.

- [ ] Check **Zellij executable** and **Version** against your package.
  Another copy on PATH produces a warning. Only the selected binary runs.
- [ ] Look for **Native parser**. Doctor asks Zellij to validate the source
  and selected local layout. It checks preference rendering separately in
  memory and compares an existing layout snapshot against the expected
  contents. It skips plugin downloads and does not open a session.
- [ ] Expect exit code `0` when checks succeed. Review any `[WARN]` lines,
  such as a needed repair download. A failed check prints `[FAIL]`, sets
  `ok` to false and exits with `1`. A misspelled layout can prompt a suggestion.
- [ ] For a copied launcher, a mismatch with an adjacent source checkout
  means you should [compare the installed helpers](INSTALLATION_OPTIONS.md#standalone-launcher-helpers).
  Doctor can compare only helpers it can locate.

Keep old config and layout snapshots for live or recoverable sessions.
A high count alone does not mean any file is safe to delete. Older launchers
also wrote retry records. Current versions ignore them. Inspection leaves
these files untouched.

## Local preferences

[Save or reset preferences](GENERALIZATION.md) with `tools/manage.py configure`.
The launcher reads `.zellij-config-local.json` beside the selected config file
and applies it to **new sessions**. Shared KDL and version pins stay untouched.

For ordinary compact layouts without local preferences, `zj` passes the
source file and resource directory directly to Zellij. Preferences or a
managed plugin cause it to prepare a private config snapshot. Preferences
also render named layouts, so **Effective layout directory** in `doctor` can
differ from **Layout source directory**. Start a new session to test changes.

## Layouts and themes

Choose a [workspace layout](QUICK_START.md#work-on-a-project) with `-n`.
Each file in [layouts/](../layouts/) has a companion `.swap.kdl` that
controls pane arrangements. Cycle them with **Alt+[** and **Alt+]**.

Catppuccin Mocha is built in. To try a custom theme in the active config
folder, follow these steps.

- [ ] Copy [the starter file](../themes/example-custom.kdl.example) to
  `themes/my-custom.kdl`. Confirm the name inside `themes` is `my-custom`.
  Zellij ignores files ending in `.kdl.example`.
- [ ] Change a visible color, then save `--theme my-custom` with the
  [preferences command](GENERALIZATION.md#preference-options). Run the
  display command again and look for `"theme": "my-custom"`.
- [ ] Start a new session with `zj -s theme-test -n default`. Check the
  edited color in the relevant UI element. If it looks unchanged,
  [check the active files](TROUBLESHOOTING.md#settings-have-no-effect).

Use **KDL v1** in [config.kdl](../config.kdl), layouts and themes.
Write booleans as `true` or `false`. Terminate inline nodes with a semicolon,
as in `pane { name "shell"; }`. See the [KDL sheet](../cheatsheets/kdl-syntax-cheatsheet.html).

## Keybindings

The shared config extends Zellij’s default bindings. **F12** locks and
unlocks, leaving **Ctrl+g** for applications. **Ctrl+q** is unbound.
In Normal, **Alt+/** opens [Key bindings](QUICK_START.md#find-a-shortcut).
**Ctrl+o**, then **h** does the same. **Ctrl+o**, then **c** opens all Settings.
If an application uses Alt+/, lock first. To free it permanently in your own
KDL, remove the `bind "Alt /"` block from `normal`.

Fresh sessions use portable separators (`simplified_ui true`) and skip
startup tips and release notes. Set `show_startup_tips` or `show_release_notes`
to `true` in your own config to restore those screens.

**Detach with Ctrl+o, d to leave just your client. Quit ends the session
for all clients.** Both `zj` and `zellij` use [native confirmation](https://zellij.dev/documentation/options.html#on_quit).
**Ctrl+o**, then **q** runs `Quit` with `on_quit "ask_quit"`.
Quit is preselected. Use **Esc** to cancel or select Detach and press
**Enter**. Keep **Always do this** off to keep the prompt. Closing a
terminal window uses the separate `on_force_close "detach"` setting.

[Everyday shortcuts](QUICK_START.md#keys-you-will-use-most) ·
[Group pane actions](QUICK_START.md#close-several-panes) ·
[Printable key reference](../cheatsheets/zellij-cheatsheet.html)

### Ctrl keys print keyboard reports in a Windows console

If you see `[111;5u` or `[112;5u`, [check the lock mode and terminal host](TROUBLESHOOTING.md#ctrl-keys-print-keyboard-reports-in-a-windows-console).

## Plugins and permissions

Zellij asks for permissions when a plugin needs them. Approve only actions
you trust. A verified hash identifies the plugin bytes. It cannot tell you
whether to allow a plugin to run commands.

The built-in `compact-bar`, settings, session manager and file browser ship
with Zellij. Only the optional [zjstatus layout](ZJSTATUS.md) needs an external plugin.
It requests `ReadApplicationState`, `ChangeApplicationState` and `RunCommands`
even with the Git widget off. Click the one-line bar to focus the prompt.
If unsure, decline and use `-n default`.

### How the launcher verifies plugins

For the shipped `default`, `minimal` and `dev` layouts, `zj` skips plugin
downloads, hashing and automatic checks. A local layout preference also
works. An explicit `-n` or `--layout` takes precedence. Custom names, paths,
inline layouts, additional plugins and startup overrides can require
preparation because their contents are unknown to the launcher.

For `zjstatus` the launcher matches the [alias](../config.kdl) to the adjacent
[version inventory](../versions.json). Separate deployments use absolute
`file:` locations and a `.zellij-config-versions.json` ledger. The launcher
checks its cache, then the bundled `plugins/zjstatus.wasm`. Only if both
are missing or invalid does it try the pinned HTTPS release. Each source
must pass file size, SHA-256 and WebAssembly header checks. A valid cache
and bundle share the same digest, so the launcher never retries a download
just to replace a verified local copy. Recovery writes to the private cache
and leaves the checkout unchanged.
[Offline mode](QUICK_START.md#start-without-a-network-connection) permits only
verified local copies. If none is available the optional launch stops. If the pin is missing or
mismatched, restore the checkout files or rerun setup for a deployment.

Use `zj -s dashboard -n zjstatus` for a verified new session. Plain `zellij`
manages its own downloads. The launcher cannot verify arbitrary custom URLs
or intercept plugins loaded later inside a running session. Reattaching
keeps the server’s existing resources. Keep [state and caches](GENERALIZATION.md#executables-and-paths)
for running and recoverable sessions.

**If a plugin fails to load**

- [ ] Run `zj doctor`. Check **Source config** first. The cache path alone
  doesn’t prove that a plugin loaded.
- [ ] In a Git checkout, run `python3 tools/manage.py check --static`
  (Windows `py -3 tools/manage.py check --static`). Look for `checksums`
  in the success message. If the check names a missing or changed file,
  [update or restore the checkout](INSTALL.md#update-the-checkout) before retrying.
- [ ] Try the [offline launch](QUICK_START.md#start-without-a-network-connection)
  with `-n zjstatus` in a new session. Compare its behavior with
  the [terminal checklist](../cheatsheets/verification-checklist.html).

## Update notices

For a live comparison of eligible GitHub plugin release tags, run
`zj --check-updates`. To check a different file,
append its path, for example `zj --check-updates ./config.kdl`. The Unix
wrapper `./check.sh --updates ./config.kdl` uses the same check.

| Exit code | Meaning |
| --- | --- |
| `0` | All eligible pins match the latest releases. |
| `1` | A tag differs. A different tag may be older. |
| `2` | Offline, incomplete, unavailable or no eligible release pins. A partial report can still show differences. |

To see the exit code immediately after the command, use `echo $?` in Bash
or zsh, `echo $status` in fish, `$LASTEXITCODE` in PowerShell or
`echo %ERRORLEVEL%` in Command Prompt.

**Background notices are off by default.** To enable them for the current
terminal, use the matching command before starting a session that uses
zjstatus. Compact layouts skip the worker. Use the explicit check above
from any layout.

| Shell | Enable | Restore the default |
| --- | --- | --- |
| PowerShell | `$env:ZJ_AUTO_UPDATE_CHECK = "1"` | `Remove-Item Env:ZJ_AUTO_UPDATE_CHECK` |
| Command Prompt | `set "ZJ_AUTO_UPDATE_CHECK=1"` | `set "ZJ_AUTO_UPDATE_CHECK="` |
| Bash or zsh | `export ZJ_AUTO_UPDATE_CHECK=1` | `unset ZJ_AUTO_UPDATE_CHECK` |
| Fish | `set -gx ZJ_AUTO_UPDATE_CHECK 1` | `set -e ZJ_AUTO_UPDATE_CHECK` |

- [ ] Run `zj doctor`. Check **Automatic plugin checks**. Only the exact
  value `1` enables them. Offline mode and `ZJ_NO_UPDATE_CHECK` take priority.
- [ ] Clear the variable and repeat. Expect `off`.

A later launch displays a difference or failure once. Completed scans wait
30 days, incomplete scans retry after a day, and a crashed worker’s reservation
expires after ten minutes. The reports omit unrecognized URLs.

Use `ZJ_NO_UPDATE_CHECK=1` to skip automatic notices. `ZJ_OFFLINE=1` also
disables explicit launcher checks and startup downloads. Clear either variable
to turn it off. These checks leave all pins unchanged.

For everyday upgrades, [update the package and Git checkout](INSTALL.md#update-the-checkout).
Maintainers can [compare Zellij and plugin versions](../VERSIONS.md#change-repository-pins)
with `versions check`, which returns success for a completed query even if tags differ.

## Recovery and backups

| What changed | How to recover |
| --- | --- |
| Git checkout | [Roll back a revision](INSTALL.md#roll-back-a-checkout-update) or [put back the original folder](INSTALL.md#undo-a-direct-installation) |
| Local settings | [Reset preferences](GENERALIZATION.md#reset-local-preferences) or restore your saved JSON |
| Separate deployment | [Restore the latest snapshot](INSTALLATION_OPTIONS.md#restore-a-deployment) |
| Running or saved workspace | [Reattach by name](QUICK_START.md#return-to-your-workspace) |

### Deployment snapshots and locks

Normal setup preserves unrelated files and replaces shipped files with the
same names. It validates retained custom layouts too. Redeploy after moving
a target because its plugin paths are absolute. Avoid editing or pulling the
source while setup is running.

A replacement saves the previous tree in a private directory beside the
target. `snapshot.json` records creation order and `tree/` holds the full
config, including local choices. Legacy timestamped backups are also
recognized. Restore validates the newest snapshot using its own plugin
hashes when available. The helpers and Zellij must still be available.

If validation fails, review the named snapshot, ledger or recovery journal.
Restore stops on damaged metadata or a symlink in place of the saved tree.
It will not silently fall back to an older backup. Preserve the journal and
snapshots while investigating.

Setup, restore and preference writes share a lock beside the physical target.
Its parent must be writable. A lock file can remain after its owner exits.
Wait for a busy helper and retry. Never remove a lock to bypass a running
operation. Manual edits and Git operations do not share this lock.

## Session recovery, clipboard and terminal behavior

Zellij saves session structure every 60 seconds with `session_serialization true`.
After a crash or reboot, use `zj attach --create project` with your actual name.
If no saved session exists, that command creates a new one. With
`serialize_pane_viewport false`, previous screen contents stay out of the snapshot.

A restored editor may have no shell beneath it. The separate `shell` tab
can keep the workspace alive if that editor exits. The `minimal` layout
has only one pane. Save your work and use your editor’s own recovery for
unsaved buffers. [Test recovery on your machine](../cheatsheets/verification-checklist.html#item-6).

Scrollback editing needs `EDITOR`, `VISUAL` or a configured `scrollback_editor`.
Clipboard copy uses OSC 52 by default, including over SSH. Your terminal
must allow it. [Check clipboard behavior](TROUBLESHOOTING.md#copying-text-does-nothing)
before setting a platform-specific `copy_command`.

## Validation and debugging

- [ ] From the checkout, run `zellij --config-dir . setup --check`. Check
  that the report names your `config.kdl` and says `[CONFIG FILE]: Well defined.`
- [ ] Compare edited option names with `zellij setup --dump-config`.
  Unknown options can pass parsing. [Run the full checks](CONTRIBUTING.md#run-the-checks-from-a-fresh-checkout)
  to validate the layout pairs and preferences too.
- [ ] Try the change in a new session. Use the [terminal checklist](../cheatsheets/verification-checklist.html)
  to verify the keys, clipboard or display you changed.
