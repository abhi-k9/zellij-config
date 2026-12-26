# Local preferences

[Home](../README.md) · [Options](#preference-options) ·
[Clock and Git](#timezones-and-optional-commands) ·
[Paths and environment](#executables-and-paths) · [Reset](#reset-local-preferences)

Use `zj` to apply personal choices without editing the shared KDL files.
Plain `zellij` reads the KDL directly and ignores the local preferences file.

## Save choices outside shared KDL

Start in the [Git checkout](INSTALL.md#update-the-checkout). The examples use
the current folder (`.`) as the active config. For a [separate deployment](INSTALLATION_OPTIONS.md#deploy-a-separate-copy),
run the same commands from the source checkout and replace `.` after
`--config-dir` with the deployed directory. Check `zj doctor` first if
you use [custom config selectors](CONFIGURATION.md#config-directory-selection).

Try the richer status bar with a UTC clock. If you already have a
`.zellij-config-local.json`, save a copy first so you can put your exact
settings back. Use an unused session name and run **one line at a time**.

- [ ] **Preview.** Look for `Would write` and the intended settings path.
  The preview includes `"layout": "zjstatus"` and `"timezone": "UTC"`.
  If the folder is wrong, correct `--config-dir` before saving.
- [ ] **Save.** Look for `Saved` with the same path. Git ignores this file.
  Your tracked `config.kdl` and layouts should be unchanged.
- [ ] **Launch.** Look for a 24-hour clock on the right of the new bar.
  Compare the time with UTC. If a permission request appears, review it
  before deciding whether to allow it.

**Linux, WSL or macOS**

```sh
python3 tools/manage.py configure --config-dir . --layout zjstatus --timezone UTC --dry-run
python3 tools/manage.py configure --config-dir . --layout zjstatus --timezone UTC
./launcher/zj --config-dir . -s status-demo
```

**Windows PowerShell or Command Prompt**

```bat
py -3 tools/manage.py configure --config-dir . --layout zjstatus --timezone UTC --dry-run
py -3 tools/manage.py configure --config-dir . --layout zjstatus --timezone UTC
.\launcher\zj.cmd --config-dir . -s status-demo
```

Use `python` if `py -3` is unavailable. The bar [requests permission to run
commands](CONFIGURATION.md#plugins-and-permissions) even with Git disabled.
Choose `default` to keep the built-in compact bar. If only the old bar
appears, [check which files the launcher uses](TROUBLESHOOTING.md#settings-have-no-effect).

A deployment preserves the target’s own preferences and ignores those in
the source checkout. Reattaching keeps the running session’s settings.

## Preference options

Run `python3 tools/manage.py configure --config-dir .` to display the resolved
preferences without saving. On Windows use `py -3` for `python3`. Append any
of the options below to the management command. `zj configure` would forward
the command to Zellij.

| Option | Effect |
| --- | --- |
| `--profile portable` | Independent sessions, UTC, Git widget and debug export off |
| `--profile classic` | Autoattach to `main`, Denver time, Git widget and debug export on |
| `--layout NAME` | Choose [default, dev, minimal or zjstatus](QUICK_START.md#work-on-a-project) |
| `--timezone ZONE` | Set the zjstatus clock, for example `Europe/Paris` |
| `--git-status on/off` | Show or hide the branch in zjstatus |
| `--theme NAME` | Select a built-in or [custom theme](CONFIGURATION.md#layouts-and-themes) |
| `--pane-frames on/off` | Override the frame choice for the saved layout |
| `--lock-key F12` or `--lock-key "Ctrl g"` | Choose the key that locks and unlocks |
| `--session-name NAME` | Use a fixed session name |
| `--attach-to-session on/off` | Control automatic attachment to that session |
| `--project-sessions` | Clear the fixed name and automatic attachment. Use separately from the two options above. |
| `--rust-backtrace on/off` | Control the `RUST_BACKTRACE=1` export in panes |
| `--dry-run` | Preview the change without writing, downloading or running Zellij |
| `--reset` | Remove all local choices. Use separately from preference changes. |

For options separated by `/`, choose one value. Both profiles start with
`default`, Catppuccin Mocha, pane frames on, **F12** and [native quit confirmation](QUICK_START.md#detach-or-quit).
The `classic` profile enables the Git widget but you still need the `zjstatus`
layout to see it.

### How overrides work

- Without a local file, your KDL controls these settings. The display command
  shows the portable preset in that case, even if you edited the KDL.
- Saving any option applies a **complete preset** plus your explicit choices.
  Even `{"schema": 1}` selects all portable values. Other KDL settings stay intact.
- Each change preserves earlier explicit options, including when switching
  profiles. [Reset](#reset-local-preferences) first for a clean preset.
- Session and layout flags on the launch command take precedence for that
  launch. Use named layouts to pick up rendered preferences. A path to a
  layout file loads that file directly.

If you edit the JSON by hand, use a regular UTF-8 file no larger than 64 KiB.
The helper rejects unknown or duplicate keys, invalid types and control
characters. It ignores the [retired quit preference](MIGRATE.md#upgrade-an-existing-checkout). Files in the same config directory share one preferences file.

```json
{
  "schema": 1,
  "profile": "portable",
  "layout": "zjstatus",
  "timezone": "UTC",
  "git_status": false
}
```

## Timezones and optional commands

The saved `zjstatus` layout turns frames off unless you explicitly set
`--pane-frames`. Choosing it only with `-n zjstatus` leaves the frame setting
unchanged. Press **Ctrl+p**, then **z** to toggle frames for the session.

- **Clock** — `UTC`, `Etc/UTC` and `America/Denver` work without extra
  Python packages. Other IANA zones use Python’s `zoneinfo` database.
  If a zone is unavailable, install system timezone data or the `tzdata`
  package for the Python interpreter the launcher uses.
- **Git** — [`start:branch`](ZJSTATUS.md#clock-and-git) reports the startup directory with `--git-status on`.
  Changing focus or directories in a pane leaves the widget there. If Git
  is missing from PATH, the launcher disables the widget for that launch
  and keeps the saved choice.
- **Colors** — The bar has its own Mocha palette. The Zellij theme preference
  controls the rest of the workspace.

## Reset local preferences

To undo only the demo, restore your saved JSON if you had one. To remove
**all** local choices, back up the file first. On Windows use `py -3` for
`python3`. Use the same config directory you chose when saving.

- [ ] Run `python3 tools/manage.py configure --config-dir . --reset --dry-run`.
  `Would remove` should name the intended `.zellij-config-local.json`.
- [ ] Repeat without `--dry-run`. Expect `Removed local preferences`.
  The JSON file should be gone and `config.kdl` should still be present.
- [ ] Start a fresh `zj` session without `-n`. With the shipped KDL you should
  see the default tabs and compact bar again.

If a write fails, [check the target lock and parent directory](CONFIGURATION.md#deployment-snapshots-and-locks).

## Executables and paths

[Config selection](CONFIGURATION.md#config-directory-selection) determines
which directory supplies your settings. Use these optional variables for the
launcher itself.

| Variable | Purpose |
| --- | --- |
| `ZJ_PYTHON` | One Python 3.10+ executable path without arguments. The wrappers otherwise try `python3` then `python` on Unix, or `py -3` then `python` on Windows. |
| `ZJ_ZELLIJ_BIN` | One Zellij executable for the launcher, setup and full validation. An invalid override fails. Leave unset to use PATH. |
| `ZJ_STATE_DIR` | Writable private directory for runtime snapshots, plugin cache and update notices |
| `ZJ_AUTO_UPDATE_CHECK` | Set to exactly `1` to opt into [background notices](CONFIGURATION.md#update-notices). Off by default. |
| `ZJ_OFFLINE` | [Use verified local plugins](QUICK_START.md#start-without-a-network-connection) and skip launcher update checks |
| `ZJ_NO_UPDATE_CHECK` | Skip [automatic notices](CONFIGURATION.md#update-notices) while allowing repair downloads |

The two disabling switches take priority and accept any nonempty value, including `0`. Clear or
unset them to turn them off. Paths may contain spaces. Use the checkout’s
launcher directly or [install a complete helper copy](INSTALLATION_OPTIONS.md#standalone-launcher-helpers).
External symlinks to just the wrapper are unsupported.

By default, state lives in `${XDG_STATE_HOME:-~/.local/state}/zellij-config` on
Unix or `%LOCALAPPDATA%\zellij-config` on Windows. Keep snapshots used by
running or recoverable sessions. These files persist independently of
[setup backups](CONFIGURATION.md#recovery-and-backups).
