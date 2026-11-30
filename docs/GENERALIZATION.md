# Portable defaults and local preferences

The shared files provide independent sessions, an F12 lock toggle that leaves
`Ctrl+g` available to applications, no pane debug export, and a UTC zjstatus clock
with no Git command.
The shared quit binding opens a [confirmation dialog](QUIT_CONFIRMATION.md);
`Ctrl+o`, then `q` never quits until you answer its question with `y`.
Platform application commands in commented examples remain opt-ins. The default layout
still has `main` and `shell` tabs; these names do not force a session called
`main`. The `minimal` layout has a single shell and compact bar.

## Save choices outside shared KDL

Run from the checkout, using `python` instead of `python3` on Windows and
`.\launcher\zj.cmd` for launcher examples. If bare `zj` selects a policy-blocked
PowerShell script, use the [CMD workaround](../README.md#windows-powershell-says-scripts-are-disabled).

```sh
python3 tools/manage.py configure --config-dir . --profile portable --dry-run
python3 tools/manage.py configure --config-dir . --timezone Europe/Paris --layout zjstatus
./launcher/zj --config-dir . -s project -n zjstatus
```

`configure` saves preferences in `.zellij-config-local.json` in the chosen config
directory. This gitignored file uses schema version 1; unknown fields, duplicate
JSON keys, wrong types and control characters in strings are rejected. Symlinks
are rejected and the file is limited to 64 KiB of encoded UTF-8, including JSON
formatting. Both saved changes and dry runs check that limit before replacing an
existing preference file; a rejected change leaves the previous choices intact.
A missing file leaves the actual source KDL in control, including any manual source edits.
CLI options are optional, and explicit preferences override the selected preset.
Changing one option preserves unspecified existing choices. Switching profiles
also preserves explicit overrides; use `--reset` first to discard them. Running
`configure --config-dir DIRECTORY` without preference options prints the resolved
preference values without writing. If no local file exists, that display shows
portable preset values; it does not inspect or dump the source KDL. `--project-sessions` cannot be combined with
`--session-name` or `--attach-to-session`; `--reset` cannot be combined with
preference changes.

A local file selects a complete preset and then applies its explicit keys. It is
not a sparse KDL overlay: even `{ "schema": 1 }` applies all portable preference
values to their managed settings. Settings outside that preference schema stay
in the source KDL. For example:

```json
{
  "schema": 1,
  "profile": "portable",
  "layout": "zjstatus",
  "timezone": "UTC",
  "git_status": false
}
```

`configure --dry-run` checks the schema and helper-supported KDL syntax without
requiring Zellij. It does not prove that a custom theme exists or that a selected
terminal supports the keys, glyphs or clipboard protocol. Run the full repository
check and the on-machine checks before relying on new choices.

`zj` renders private config and layout snapshots when local preferences apply. Source
files and version pins stay unchanged; already running sessions retain their
snapshots. Plain `zellij` reads KDL directly and always ignores local JSON. Setup
for a separate deployed directory preserves that target's preferences and
validates a rendered temporary copy, without baking choices into deployed KDL
or copying preferences from the source checkout. `zj` applies the target's JSON
on startup; `--reset` restores the source KDL's settings for the next new session.
Detaching and reattaching does not reload a running session's snapshot. Use a new
name for a test session, or save work before fully stopping and recreating an old
one.

Preference writes and resets share setup's lock beside the physical config
directory. Its parent must be writable. If another helper is using it, retry
after that operation finishes; do not delete the lock file. This prevents setup
from overwriting preferences saved during staging. Dry runs and preference
display create no lock. Manual editor writes are outside this coordination.

Preferences are read beside the selected config file, so different config files
in the same directory share that local preferences file. Explicit config-directory
selection can still supply separate layouts/themes. The launcher snapshots
layout pairs and keeps theme lookup in the selected resource directory. An
explicit layout file path is outside these layout preference overrides, including
paths to shipped files. Use a named layout such as `--layout zjstatus` to apply
the rendered timezone and Git settings. Without local preferences, the launcher
can still snapshot managed plugin locations in the config, but layouts remain
in the original resource directory.

| Option | Choice |
| --- | --- |
| `--config-dir DIRECTORY` | Select the config directory containing the local file |
| `--profile portable` | Independent sessions, F12, popup quit confirmation, UTC, no Git/debug export |
| `--profile classic` | Session `main` with autoattach, F12, popup quit confirmation, Denver, Git widget and debug export |
| `--timezone ZONE` | IANA clock timezone, such as `Europe/Paris` or `Etc/UTC` |
| `--git-status on/off` | Enable/disable the startup-directory Git widget |
| `--layout NAME` | `default`, `dev`, `zjstatus` or `minimal` |
| `--session-name NAME` | Choose a fixed session name |
| `--attach-to-session on/off` | Enable/disable automatic attachment to that session |
| `--project-sessions` | Clear the fixed session name and automatic attachment |
| `--rust-backtrace on/off` | Enable/disable the `RUST_BACKTRACE=1` pane export |
| `--lock-key "Ctrl g"` or `--lock-key F12` | Select the lock toggle |
| `--quit-confirmation popup/status/native` | Plugin popup (default), status line, or Zellij’s native close dialog |
| `--theme NAME` | Select a Zellij theme; default is `catppuccin-mocha` |
| `--pane-frames on/off` | Select pane frames; defaults off for a selected zjstatus layout |
| `--dry-run` | Preview without writing |
| `--reset` | Remove the local file and return to shared defaults |

Both presets default to F12. Existing schema-1 preference files that omit
`lock_key` inherit F12 without being rewritten; an explicit `"lock_key": "Ctrl g"`
remains respected. To change that explicit choice, run
`python3 tools/manage.py configure --config-dir . --lock-key F12`.
Start a fresh session after updating: existing sessions keep their old bindings.
Refresh any standalone installed helpers with `install --launcher-only` from the
updated checkout so their portable preset also uses F12. Confirm that your
terminal forwards F12; some keyboards require Fn+F12.

Both presets default to `"quit_confirmation": "popup"`; existing schema-1 files
that omit the field inherit that choice. Save `--quit-confirmation status` to use
a single-line overlay above the existing bar, or `popup` to return to the dialog.
Both require an unmodified `y` to quit; `n` and `Esc` cancel. Status style also
requests permission to read pane/tab geometry. See
[display styles and permissions](QUIT_CONFIRMATION.md#choose-a-display-style).

The timezone and Git choices affect the optional zjstatus bar; enabling Git does
not select that layout. Likewise, automatic frame disabling follows the saved
`layout: "zjstatus"` preference. Selecting zjstatus only with a Zellij CLI flag
does not change that saved frame choice; use `--pane-frames off` explicitly if
needed. Zellij's own session/layout CLI selectors still take precedence over
the corresponding generated config settings.

For example, keep the previous workflow but choose a different clock:

```sh
python3 tools/manage.py configure --config-dir . --profile classic --timezone Europe/Paris
./launcher/zj --config-dir . attach --create main
```

## Executables and paths

Config directories still follow Zellij's platform conventions. Explicit
`--config`, `--config-dir`, `ZELLIJ_CONFIG_FILE` and `ZELLIJ_CONFIG_DIR` selectors
retain their roles; see [directory selection](CONFIGURATION.md#config-directory-selection).

`ZJ_PYTHON` accepts one Python 3.10+ interpreter path, without arguments.
`ZJ_ZELLIJ_BIN` accepts one Zellij executable path and is shared by launch,
setup and full validation. `ZJ_STATE_DIR` selects the private launcher runtime
and update-state directory. These overrides support paths with spaces. Otherwise
the wrappers try Unix `python3` then `python`, or Windows `py -3`/`python`, with
Zellij on PATH. Invoke real script paths or install helpers with
`--launcher-only`; external symlink entry points are unsupported.

Use `python3 tools/manage.py configure ...` from the source checkout for the
preference command. The `zj` wrapper forwards arguments to Zellij; `zj configure`
does not invoke the helper's `configure` subcommand.

Default launcher state lives under `${XDG_STATE_HOME:-~/.local/state}/zellij-config`
on Unix or `%LOCALAPPDATA%\zellij-config` on Windows.
Offline startup still needs writable state for verified plugin/config snapshots.
State is separate from setup backups and is not automatically pruned. Preserve
generations referenced by running or recoverable sessions.

`ZJ_OFFLINE` and `ZJ_NO_UPDATE_CHECK` keep their existing semantics: every
nonempty value, including `0`, enables them. Unset them or use an empty value
to turn them off. `./check.sh --updates [CONFIG_FILE]` performs an explicit live
release check; ordinary checks remain deterministic and use the selected pins.

On native Windows, use PowerShell inside Windows Terminal if the older console
host prints `[111;5u`/`[112;5u` for `Ctrl+o`/`Ctrl+p` without changing Zellij's
mode. Confirm NORMAL rather than LOCKED first; unlock with F12, or `Ctrl+g` if
explicitly selected in local preferences. PowerShell is the shell, and Windows
Terminal supplies the terminal host. See the [keyboard checks](CONFIGURATION.md#ctrl-keys-print-keyboard-reports-in-a-windows-console)
for a fresh-session test and actual executable-version check. Compare terminal
hosts before changing preferences or global keyboard settings.

## Timezones and optional commands

UTC and the `classic` Denver zone work without an extra Python package. Other
explicit IANA zones are validated using Python's `zoneinfo` database. Unix
usually supplies it through the OS; Windows may need the optional `tzdata`
package installed into the selected interpreter. An unavailable zone produces a
diagnostic rather than silently selecting a different clock.

The Git widget requires Git on PATH and Zellij command-execution permission.
If Git is missing, `zj` disables the widget for that launch with a diagnostic;
the saved preference stays unchanged.
It observes the layout's startup directory, not the focused pane. It is disabled
by default; `--git-status on` or `classic` opts in. Editor, log viewer, clipboard
and shell examples require the applications and shell syntax you choose to
enable. The shared config does not install or auto-select those applications.

The `theme` preference selects Zellij's theme. The optional zjstatus layout keeps
its own Mocha palette; changing the Zellij theme does not recolor that palette.

At the portability review, zjstatus `v0.25.0`, Monocle `v0.100.2` and multitask
`v0.45.1` matched the published stable releases and freshly downloaded bytes.
That historical result established artifact identity, not every interactive
plugin's compatibility. Monocle's published binary later reproduced a mouse
payload crash on Zellij 0.45.1; the current inventory uses a source build against
that SDK. `monocle` and `confirm-quit` require reviewed rebuilds, while the version
updater checks the two upstream release plugins. See [current pins](../VERSIONS.md)
and [Monocle troubleshooting](TROUBLESHOOTING.md#monocle-payload-error).

## Migration and validation checklist

1. Inspect local edits before pulling. Keep personal KDL edits until the desired
   choices are represented by local preferences.
2. Preview `configure --config-dir DIRECTORY --profile classic --dry-run` if
   preserving the old workflow, or choose individual portable preferences.
3. Save the choices, then start a new named `zj` session with an explicit layout.
   Reattach to existing sessions by their actual names; do not infer the session
   name from a tab called `main`.
4. Run `./check.sh` and `python3 -m unittest discover -s tests -v` with the
   selected Zellij executable. `./check.sh --static` omits real-binary parsing.
5. For a separate deployment, preview and rerun setup against that target. Check
   that its own preferences survive, then exercise restore in a scratch target.
6. On the target terminal, check lock/unlock, clipboard locally and over SSH,
   fonts, permissions, Git cwd, timezone, detach/reattach and recovery. Test the
   single-tab exit behavior when choosing `minimal`.

Native CI covers Linux/macOS/Windows helpers and parser regressions. It does not
establish interactive clipboard, font, permission or crash/reboot behavior; use
the [on-machine checklist](../cheatsheets/verification-checklist.html).
