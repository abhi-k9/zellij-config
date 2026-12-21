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
- **Resources** — When `zj` prepares a snapshot, it looks for layouts and
  themes under `--config-dir`, then `ZELLIJ_CONFIG_DIR`, then the selected
  config file’s parent. Active `layout_dir` and `theme_dir` in KDL can
  override those locations. Resolve relative paths from your working
  directory. Use the same working directory for `configure` and launch.
- **Argument order** — Put root selectors before subcommands. In
  `zj --config-dir /path/to/config attach -c project`, the second option
  means `attach --create`. At the root, `-c` selects the config file.
  Arguments after `--` pass through to the command.

## Local preferences

[Save or reset preferences](GENERALIZATION.md) with `tools/manage.py configure`.
The launcher reads `.zellij-config-local.json` beside the selected config file
and applies it to **new sessions**. Shared KDL and version pins stay untouched.

For managed plugin aliases or preferences, `zj` prepares a private config
snapshot. With preferences it also renders named layouts, so **Effective
layout directory** in `doctor` can differ from **Layout source directory**.
Without either, Zellij handles resource discovery directly. Reattaching
keeps a running session’s startup settings.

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
In Session mode (**Ctrl+o**), **q** opens [quit confirmation](QUIT_CONFIRMATION.md),
**m** opens Monocle and **h** opens the built-in configuration screen.

[Everyday shortcuts](QUICK_START.md#keys-you-will-use-most) ·
[Group pane actions](QUICK_START.md#close-several-panes) ·
[Printable key reference](../cheatsheets/zellij-cheatsheet.html)

### Ctrl keys print keyboard reports in a Windows console

If you see `[111;5u` or `[112;5u`, [check the lock mode and terminal host](TROUBLESHOOTING.md#ctrl-keys-print-keyboard-reports-in-a-windows-console).

## Plugins and permissions

Zellij asks for permissions when a plugin needs them. Approve only actions
you trust. A verified hash identifies the plugin bytes. It cannot tell you
whether to allow a plugin to run commands.

| Alias | How it starts | What to review |
| --- | --- | --- |
| `monocle` | **Ctrl+o**, then **m** | Searches filenames and contents. Requests `OpenFiles`, `ChangeApplicationState` and `OpenTerminalsOrPlugins`. |
| `confirm-quit` | **Ctrl+o**, then **q** with popup or status style | Can change application state. Status also reads pane geometry. [Compare quit styles](QUIT_CONFIRMATION.md#choose-a-display-style). |
| `zjstatus` | Select the `zjstatus` layout | Requests `ReadApplicationState`, `ChangeApplicationState` and `RunCommands` even with the Git widget off. Click the bar to focus a truncated prompt. |
| `multitask` | [Open the editor and send the run message](../cheatsheets/zellij-plugins-cheatsheet.html#multitask) | Can read and change application state, open files and run host commands. Review the tasks, shell and working directory before triggering a run. |

### How the launcher verifies plugins

The checkout’s [aliases](../config.kdl) point to HTTPS locations.
Plain `zellij` uses its own downloader and cache. In a deployed copy,
setup writes absolute `file:` locations.

`zj` verifies only aliases matching the adjacent [version inventory](../versions.json).
A deployment’s `.zellij-config-versions.json` takes priority over any unrelated
`versions.json`. If that metadata is damaged, [refresh the deployment](INSTALLATION_OPTIONS.md#deploy-a-separate-copy)
from a reviewed checkout. Custom URLs in arbitrary layouts are outside this check.

- **zjstatus and Multitask** — The launcher checks a cached release against
  its SHA-256, attempts the pinned release if needed and verifies the bundled
  fallback if fetching fails. After a failed download it waits up to five
  minutes before retrying that pin, unless the fallback is unusable.
- **Monocle and quit confirmation** — These use [repository builds](../VERSIONS.md).
  The launcher verifies a cached local copy or the bundled bytes without
  requesting an upstream release.

If no verified copy is available, startup fails. [Offline mode](QUICK_START.md#start-without-a-network-connection)
skips downloads and keeps verification enabled. Keep the [launcher state](GENERALIZATION.md#executables-and-paths)
used by running and recoverable sessions.

**If a plugin fails to load**

- [ ] Run `zj doctor`. Check **Source config** first. The cache path alone
  doesn’t prove that a plugin loaded.
- [ ] In a Git checkout, run `python3 tools/manage.py check --static`
  (Windows `py -3 tools/manage.py check --static`). Look for `checksums`
  in the success message. If the check names a missing or changed file,
  [update or restore the checkout](INSTALL.md#update-the-checkout) before retrying.
- [ ] Try the [offline launch](QUICK_START.md#start-without-a-network-connection)
  and open the affected plugin in a new session. Compare its behavior with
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

Automatic checks run in the background for each config and set of pins.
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
