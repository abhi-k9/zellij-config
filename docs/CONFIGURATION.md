# Zellij configuration guide

For a first session and common daily tasks, start with the
[quick start](QUICK_START.md).
For Monocle mouse crashes, terminal color replies appearing in Fish or a border
gap after nested sessions, see [troubleshooting](TROUBLESHOOTING.md).

The config targets the version selected in [VERSIONS.md](../VERSIONS.md).
Catppuccin Mocha is built into Zellij; the custom theme file is an optional
template. Files use **KDL v1**, not KDL v2. Inline blocks need semicolons:
`pane { name "shell"; }`.

## Installation and updates

Clone directly into the chosen config directory and start the checked-in
`launcher/zj` (Unix) or `launcher/zj.cmd` (Windows, including PowerShell), as shown
in the [installation guide](INSTALL.md). No setup step is needed. Python 3.10+ is
required for the launcher/helpers. Plain Zellij can use the root config with
HTTPS aliases; the launcher implements automatic bundled fallback.

If PowerShell reports that `zj.ps1` cannot be loaded because running scripts is
disabled, run `zj.cmd` explicitly. PowerShell can select `.ps1` when you type
bare `zj`; the CMD wrapper runs the same Python helper without an execution-policy
change. For the current session, `Set-Alias -Name zj -Value zj.cmd` keeps the short
command. This alias does not survive closing PowerShell or opening a new terminal.
Putting it in `$PROFILE` normally persists it, but that profile is itself a script
subject to execution policy. With scripts disabled, keep using `zj.cmd` in new
sessions. If `setup.ps1` is blocked, use
`python tools/manage.py install --launcher-only` from the full source checkout,
or `python tools/manage.py install` for a separate deployment. See the
[Windows PowerShell workaround](INSTALL.md#windows-powershell-says-scripts-are-disabled).

The repository root contains `config.kdl`, `layouts/`, `themes/` and backup
`plugins/`. `versions.json` selects the pinned artifacts; `plugins.sha256` and
`VERSIONS.md` are generated references. `docs/` contains documentation only.

The launcher first reuses a verified prior download, then attempts the pinned
HTTPS release, then verifies and uses the bundled backup if fetching fails, for
the upstream release plugins `zjstatus` and `multitask`. The repository-built
`monocle` and `confirm-quit` plugins use verified bundled bytes without a network
request.
Download/cache checksum errors cannot select unverified bytes. `ZJ_OFFLINE=1`
skips startup network access and uses a verified download cache or bundled files.
Private per-user config snapshots leave the checkout untouched. Local preferences
also produce snapshots of named layouts. Create a new session to apply changed
config or preferences; reattaching to a running session keeps its startup state.
Missing downloads run concurrently, with at most three requests in flight.
Failed downloads have a five-minute per-pin cooldown, during which backups are
still hash-verified. Changed pins and unusable backups bypass the cooldown.
In offline mode a verified private fallback can serve subsequent launches
without reading the checkout copy again. Online launches retry the release
after the cooldown.
The repository-built Monocle and quit dialog reuse their private cached WASM
after verifying its hash on every launch. A valid cached build needs no bundle
reread or repeated startup notice; a missing or corrupt cache is rebuilt from
the verified bundle without downloading.

To change versions when you choose:

```sh
python3 tools/manage.py versions check
python3 tools/manage.py versions update --all
python3 tools/manage.py versions update --plugin zjstatus=latest
python3 tools/manage.py versions update --zellij latest
./check.sh
```

Review the diff and install the selected Zellij executable if needed. A directly
cloned checkout needs no reinstall. For a separately deployed copy, run setup
again. The updater keeps pins, plugin bytes, notices and generated references
together and refuses a new artifact without a published or independently supplied
digest. If a published checksum changes under an already pinned tag, the
updater stops and leaves the pins untouched. Review the release and the
publisher's explanation before trusting replacement bytes. Changed license
terms also require review.

`versions check` skips release queries for the bundled `monocle` and
`confirm-quit` builds; `versions update --all` selects only the two upstream
release plugins and core pins. See the [Monocle build instructions](../plugin-sources/monocle/README.md)
and the dialog's [rebuild and publication process](QUIT_CONFIRMATION.md#rebuild-and-publish-the-dialog).

Selecting a Zellij tag records published binary hashes; downloading/installing
that executable is a separate `install-zellij` command. Neither changing a pin
nor accepting a published checksum proves compatibility with the config or
plugins. Run the real checks and native smoke checks with the selected executable
before using an upgrade in ongoing sessions.

## Config directory selection

The launcher's config-file selection follows this order:

| Priority | Config file |
| --- | --- |
| 1 | Explicit `--config FILE` / `-c FILE` |
| 2 | `ZELLIJ_CONFIG_FILE` |
| 3 | Explicit `--config-dir DIRECTORY`, using `DIRECTORY/config.kdl` |
| 4 | `ZELLIJ_CONFIG_DIR`, using its `config.kdl` |
| 5 | Platform directory below, using its `config.kdl` |

The last occurrence of each CLI selector wins. A config-file selector and a
config-directory selector have different jobs: an explicit directory can supply
layouts/themes without replacing an explicit config file. In particular,
`ZELLIJ_CONFIG_FILE` still wins over `--config-dir` for the file. Unset an old
file variable when intending to select an entire different checkout.

Put root selectors **before** the Zellij subcommand: for example,
`zj --config-dir /path/to/config attach -c project`. Here `attach -c` means
"create the session if missing"; it is unrelated to root `-c FILE`, which selects
a config file. `attach --create project` is the equivalent long spelling.
Arguments after `--` belong to the initial command and pass through unchanged.

When the helper prepares a runtime config, layout/theme lookup uses explicit
`--config-dir`, then `ZELLIJ_CONFIG_DIR`, then the selected config file's parent;
active KDL `layout_dir`/`theme_dir` options can override those resource paths.
Without matching managed plugin aliases or local preferences, no runtime config
is prepared: arguments pass through and Zellij's native resource discovery applies.
Relative paths use the current working directory. The launcher location alone
never selects a custom checkout.

Run `zj doctor` to see the selected executable, config, layout directories and
plugin cache without starting a session or downloading anything. To check the
current checkout even when the shell points elsewhere, run
`./launcher/zj doctor --config ./config.kdl --config-dir .` from its root.
In Windows PowerShell use
`.\launcher\zj.cmd doctor --config .\config.kdl --config-dir .`.

The installer's and `configure` command's `--config-dir` select a directory
containing `config.kdl`; they do not use `ZELLIJ_CONFIG_FILE` as a target.
Their default is `ZELLIJ_CONFIG_DIR` when set, otherwise the platform directory.
On Unix, an existing `~/.config/zellij` wins first. Linux then uses
`${XDG_CONFIG_HOME:-~/.config}/zellij`; macOS also recognizes the existing legacy
`~/Library/Application Support/org.Zellij-Contributors.Zellij` directory. Fresh
macOS installs use `~/.config/zellij`. Windows uses `%APPDATA%\Zellij\config`.

`configure` and `configure --dry-run` check named layouts in the active KDL
`layout_dir`, falling back to `layouts/` under the selected directory. If you
use a relative `layout_dir`, run both commands and the launcher from the same
working directory.

For direct cloning, that platform-specific config directory is the repository
root. For example, Linux uses `~/.config/zellij/config.kdl` and native Windows
uses `%APPDATA%\Zellij\config\config.kdl`. Both place `layouts/`, `themes/`,
`plugins/` and `launcher/` beside `config.kdl`. There is no additional internal
`config/` folder. The Windows path's final `config` is still required as part of
its default directory. See the [installation options](INSTALLATION_OPTIONS.md#custom-config-directory).

For optional setup deployment, source and destination must be separate. Relative paths and trailing separators
are normalized. Quotes, backslashes, spaces and Unicode are escaped correctly in
generated KDL. Paths containing control characters are rejected before mutation.
Use `--bin-dir` to choose the launcher directory or `--no-launcher` for config
only. PowerShell equivalents are `-ConfigDir`, `-BinDir` and `-NoLauncher`.

For a direct clone, `./setup.sh --launcher-only` installs just the `zj` helpers
into `~/.local/bin`, leaving the configuration untouched. Choose another location
with `--bin-dir /path/to/bin`, or preview with `--dry-run`. Python 3.10+ is needed
for installation; Zellij is needed when launching. Windows uses `-LauncherOnly`
and defaults to `%LOCALAPPDATA%\Programs\zellij-config\bin`.

Installed helpers are copies, not links to the source checkout. Refresh them by
rerunning launcher-only installation with the same `--bin-dir` after updating
the checkout; it needs Python but not Zellij. The installed package supports
launching and local configuration, while installation, repository checks, version
management and binary installation require the full source checkout. Launcher-only
installation cannot be combined with `--config-dir`, `--restore` or `--no-launcher`;
choose the config when launching or configuring instead.

Fish can execute `./setup.sh` and `zj` directly using their `#!/bin/sh`
interpreter line. Do not source these scripts or invoke them with `fish`.
Use `fish_add_path "$HOME/.local/bin"` after installing the helpers, or
`fish_add_path "$HOME/.config/zellij/launcher"` for the direct-clone launcher.

`ZJ_PYTHON` selects one literal Python interpreter path for every wrapper;
`ZJ_ZELLIJ_BIN` selects one literal Zellij executable path for launch, setup and
full checks. Neither accepts command arguments. Unix tries `python3` then
`python`; Windows uses `py -3`/`python`. An unusable
Windows Python alias can be bypassed with `ZJ_PYTHON`. `ZJ_STATE_DIR` overrides
the private launcher state directory; otherwise platform state conventions apply.
Use real script paths or installed helpers, since external symlink entry points
are unsupported.

## Local preferences

The shared config leaves session names and pane environment variables unset,
uses F12 to lock/unlock while freeing `Ctrl+g` for applications, and gives
zjstatus a UTC clock without command widgets. Save personal choices separately with:

```sh
python3 tools/manage.py configure --config-dir . --timezone Europe/Paris --layout dev
```

This creates a gitignored `.zellij-config-local.json` in the selected directory.
It changes no shared KDL or version pins. The launcher renders private snapshots
from preferences beside the selected config file for new sessions. Plain Zellij
does not read this JSON. Optional setup deployment preserves the target's local
file, revalidates it against the updated config, and ignores the source checkout's
preferences. Deployed KDL retains portable defaults; use `zj` to apply preferences
to either direct or deployed configs.

For the previous workflow, use `configure --config-dir . --profile classic`.
It restores session `main` with automatic attachment, F12 locking, Denver time,
the startup-directory Git widget, and `RUST_BACKTRACE=1` in panes. Individual
options can override the preset. `--project-sessions` clears the singleton
session choice, `--reset` removes the local file, and `--dry-run` previews without
writing. Individual options retain unspecified existing choices, including
explicit overrides when changing profiles. Running `configure --config-dir .`
without changes prints resolved preference settings without writing. This is not
a dump of the actual loaded KDL: without a local file it prints portable preset
values even if the source KDL has been edited. See the
[options and migration checklist](GENERALIZATION.md).

## Layouts

| Layout | Behavior |
| --- | --- |
| `default` | Two tabs: `main` for work/editor and `shell` as a safety net |
| `dev` | Editor, terminal and log-oriented development tabs |
| `zjstatus` | Optional rich status bar; read the comments about frames and permissions |
| `minimal` | One shell with a compact bar, without a separate safety tab |

Every layout has a matching `.swap.kdl`, enabling `Alt+[` and `Alt+]`.
Create a separate project session with `zellij -s project -n dev`.
`--session project --layout dev` adds tabs to an existing session. The shared
config has no forced session name; `classic` or an explicit local session name
can make a bare `--layout dev` attach to that configured session instead.

## Keybindings

Zellij's defaults remain active except for the explicit customizations:

| Key | Action |
| --- | --- |
| `F12` | Lock/unlock toggle; locking forwards other keys to the focused application |
| `Ctrl+q` | Unbound to prevent accidental quits |
| `Ctrl+o`, then `q` | Ask before quitting: `y` confirms; `n` / `Esc` cancels |
| `Ctrl+o`, then `d` | Detach and leave the session running |
| `Ctrl+o`, then `m` | Open/focus the monocle file finder |
| `Ctrl+o`, then `h` | Open the built-in configuration/keybinding screen |
| `Alt+p` | Mark/unmark the focused pane for group actions |

Both shared defaults and the `portable` / `classic` presets use F12, leaving
`Ctrl+g` available to Neovim and other applications in either lock state.
`configure --lock-key "Ctrl g"` explicitly selects Zellij's upstream lock key
instead. There is no application-specific automatic locking. Confirm that your
terminal forwards F12; some keyboards require Fn+F12.

The former third-party keybinding popup was removed because its redistribution
permission was unestablished. The built-in screen uses Zellij's actual bindings.

### Quit confirmation

By default, `Ctrl+o`, then `q` opens a fresh floating **Quit Zellij?** dialog. Only unmodified
`y` confirms; `n` or `Esc` cancels, and Enter does not confirm. Its initial
`ChangeApplicationState` permission approval is separate from the quit answer.
If the popup is smaller than 26 columns or 3 content rows, enlarge it or cancel;
confirmation is disabled until the question can be displayed.

Popup is the default in both presets. To show a borderless, one-line question
above the existing bar, save
`python3 tools/manage.py configure --config-dir . --quit-confirmation status`
and start a fresh `zj` session. Switch back with `--quit-confirmation popup`.
Status style needs at least 36 columns and adds `ReadApplicationState` permission
for positioning; it leaves the bar and tiled pane geometry intact. The
[style guide](QUIT_CONFIRMATION.md#choose-a-display-style) includes JSON and
direct KDL configuration for plain Zellij.

Both plugin styles close the current client. The session and its programs stop
only when no other active clients remain. The plugin guards this binding only.

On stable Zellij 0.46 or newer, `--quit-confirmation native` selects the
[host dialog](QUIT_CONFIRMATION.md#maintenance-and-native-alternatives) for
new sessions. **Choosing Quit there ends the session for all attached clients.**
Press `Ctrl+o`, then `d` to detach and leave the workspace running.
See [behavior, permissions and rebuilding](QUIT_CONFIRMATION.md).

### Close several panes together

Zellij 0.46.1 includes visual pane selection and group actions. Mark the focused
pane with `Alt+p`, move focus with `Alt+arrows`, and repeat to mark others.
Alternatively, `Alt+left-click` toggles a pane's selection, or `Alt+left-drag`
adds panes. Mouse selection needs the default `advanced_mouse_actions` enabled
and a terminal that forwards the modified clicks.

The **Multiple Pane Select** overlay appears and handles its action keys without
taking pane focus. Review its selected count, then press `c` to close the marked
panes, or `Esc` to cancel and clear marks.
The close is immediate and stops those panes' processes; save work first.
Selection can span tabs. This is a visual group interface, not a searchable
checklist; it requires no additional third-party plugin. Opening it without any
marked panes closes it again.

### Ctrl keys print keyboard reports in a Windows console

If `Ctrl+o` prints `[111;5u` or `Ctrl+p` prints `[112;5u` and the status bar does
not change mode, first check that Zellij shows **NORMAL**, not **LOCKED**. Unlock
with F12, or `Ctrl+g` if you explicitly selected that local preference.
Locked mode forwards these keys to the application.

These strings resemble CSI-u keyboard reports. If the older console window
opened by **Windows PowerShell** prints them without changing mode, compare the
same config in **Windows Terminal**. PowerShell is the shell; Windows Terminal
is the terminal host. Open Windows Terminal and
choose its Windows PowerShell or PowerShell profile. This does not require
changing PowerShell's execution policy, Zellij keybindings or global settings.

From the full checkout, confirm the executable version in that terminal:

```powershell
if ($env:ZJ_ZELLIJ_BIN) { & $env:ZJ_ZELLIJ_BIN --version } else { zellij --version }
```

Start a fresh test session with an unused name:

```powershell
.\launcher\zj.cmd --config-dir . -s keyboard-test -n minimal
```

In NORMAL mode, press `Ctrl+o`, then `Esc`; press `Ctrl+p`, then `Esc`. The status
bar should enter Session and Pane mode respectively, without printing the
reports into the shell. Use `zj.cmd` again in new PowerShell windows: the
`Set-Alias` workaround above lasts only for the session where it was created.

Record the terminal host, actual Zellij version, and whether the executable is
native Windows or runs inside WSL when comparing results. WSL uses its Linux
executable, config paths and Unix launcher. Upstream has a similar
[Windows Ctrl-key report](https://github.com/zellij-org/zellij/issues/5017);
the [0.46.1 Windows input implementation](https://github.com/zellij-org/zellij/blob/v0.46.1/zellij-client/src/os_input_output_windows.rs#L12-L34)
selects raw terminal input when either `WT_SESSION` or `TERM` is set. Windows
Terminal sets `WT_SESSION` automatically.

## Plugins and permissions

The four managed aliases are `zjstatus`, `monocle`, `multitask` and `confirm-quit`.
`zjstatus` and `multitask` use upstream releases. The repository builds Monocle
and the adapted quit dialog with the Zellij 0.46.1 SDK. Versions,
source commits, URLs and hashes are listed in
[VERSIONS.md](../VERSIONS.md). They load on demand rather than in a background
`load_plugins` block.

The checked-in aliases use HTTPS. The launcher generates private config snapshots
with verified file locations and retains source pins for update checks. Optional
setup deployment records upstream pins in `.zellij-config-versions.json`.
Launch, diagnostics and update notices use that ledger even when the target
also contains an unrelated `versions.json`. A malformed or symlinked ledger
requires attention before launch.
Plugin permissions are granted by Zellij, not by the installer. Grant only the
permissions needed for the features you intend to use. `RunCommands` permits
host commands; WASM is not a reason to grant it indiscriminately.

`confirm-quit` requests `ChangeApplicationState` to perform native Quit. Its
optional status style also requests `ReadApplicationState` to position its line
using tab/pane geometry. It runs no host commands and needs no network or
filesystem permission. Through
`zj` and setup it always uses the verified local bundle; plain Zellij follows its
immutable HTTPS artifact alias using the native downloader/cache.

The bundled Monocle build corrects an older SDK's mouse-event payload mismatch;
its file-search behavior and permissions remain explicit. If an old session
still shows `ERROR IN PLUGIN` when moving the pointer into Monocle, start a fresh
session after updating. See [Monocle troubleshooting](TROUBLESHOOTING.md#monocle-payload-error)
for the source change and validation limits.

The pinned zjstatus build requests `ReadApplicationState`, `ChangeApplicationState`
and `RunCommands` even when the Git widget is disabled. Grant these only if you
trust the plugin. The one-row prompt can be truncated. Click the bar to focus it
before responding, or use the default layout to keep the built-in bar. Set
`pane_frames false` or toggle frames for that session with `Ctrl+p`, then `z` to
avoid competing frame management. The clock defaults to UTC. Use
`configure --timezone Europe/Paris` for another IANA timezone; see the
[timezone dependency note](GENERALIZATION.md#timezones-and-optional-commands).

The Git widget is an explicit `configure --git-status on` opt-in, also selected
by `classic`. It requires Git on PATH and command-execution permission. Its
directory is the layout's startup directory, not the focused pane; changing
panes does not retarget it. No editor, log viewer or native clipboard command is
launched by default; platform-specific command examples remain opt-ins.

## Update notices

`zj` forwards arguments literally to Zellij and periodically checks the selected
config's pins. `--config`, `-c`, `--config-dir` and their environment equivalents
are respected. Checks are cached separately for each config and pinset: a
complete scan waits 30 days, and an incomplete scan retries after one day.
A partial scan reports any different releases found before a later request
fails; a new scan replaces the previous cached notice.
Automatic requests run in a detached worker with no terminal handles; startup
reads only cached results and schedules work when due. A notice is displayed once
on a later launch after the worker finishes. Rapid launches share a reservation;
if a worker crashes, scheduling can retry after ten minutes. Workers never change
pins or the configuration. Explicit checks below run live in the foreground.

For a separately deployed config, checks validate the adjacent
`.zellij-config-versions.json` ledger before interpreting local plugin paths.
Malformed metadata produces an incomplete check (status 2). Refresh a damaged
deployment through setup from a reviewed source checkout; arbitrary JSON is not
treated as a valid inventory. The schema field must be the integer `1`, not a
boolean or floating-point value.

```sh
zj --check-updates
zj --check-updates /path/to/config.kdl
./check.sh --updates /path/to/config.kdl
```

For these launcher checks, exit status is 0 for current eligible pins, 1 for a
different latest release, and 2 for an incomplete/unavailable check or no eligible
GitHub release pins. These commands inspect plugin pins only. By contrast,
`python3 tools/manage.py versions check` checks Zellij and plugins from the source
manifest and returns success after a completed query even if tags differ.
A different tag is not necessarily newer. Release checks do not change pins or
configuration. Automatic notices update private cache files without prompting.
`ZJ_NO_UPDATE_CHECK=1`
skips startup notices; `ZJ_OFFLINE=1` also skips plugin downloads. Both Windows wrappers use this same logic; tags and URLs
are compared case-sensitively. Requests follow bounded HTTPS redirects with
timeouts; ordinary CI tests use deterministic fixtures instead of live releases.
These two environment switches treat every nonempty value, including `0`, as
enabled. Unset the variable or set an empty value to disable it.

## Recovery and backups

For a direct checkout, use Git history to review and revert tracked config changes.
The optional setup installer provides the restore mode described in the
[deployment guide](INSTALLATION_OPTIONS.md#deploy-a-separate-copy) for separately deployed copies.
New snapshots contain `snapshot.json` metadata and the original `tree/` inside a
private directory. Creation order comes from numeric metadata, independent of
lexical filename ordering. Legacy `zellij.backup-YYYYMMDD-HHMMSS[-N]` snapshots
are also readable, with numeric suffix ordering.

Setup replaces the entire staged target on restore, so stale dotfiles, including
names beginning with two dots, do not survive. Private staging names are unique
and only owned resources are cleaned up. Dry runs create no lock, staging,
backup, network request or cleanup trap. Never delete a recovery journal or
snapshot while an installer is running.

Normal deployment preserves unrelated target files but replaces `config.kdl` and
same-named shipped layouts/themes/plugins. Keep portable personal choices in the
target's local JSON or use distinct names for custom layouts and themes; direct
edits to shipped target files can be overwritten on the next setup. Deployment
writes absolute `file:` plugin locations, so redeploy after moving a deployed
tree to a different physical location. All retained target layouts are parser
checked too; an invalid custom layout can block deployment.

Setup deploys the source configuration captured when its plugin aliases were
validated. Editing that source during staging cannot introduce a new, unchecked
plugin URL into the deployed config. Avoid concurrent source changes when you
need the deployment to reflect a particular revision; the installer does not
serialize Git operations or other editors.

Launcher copying preserves unrelated files, directories and symlinks at its
wrapper names, including binary files that are not UTF-8 text. A skipped wrapper
name is reported; use a separate `--bin-dir` if needed. Zellij parser diagnostics
are decoded as UTF-8 even under a different Python locale, so configuration
errors retain non-ASCII paths and messages.

Restore selects the newest recognized snapshot and validates it before restoring
the whole config tree, including its old local preferences. Run restore from
the source checkout. It uses the snapshot's own plugin hashes when present,
so a missing source `versions.json` or `config.kdl` does not block recovery.
The Python helpers and Zellij must still be available. A corrupt selected
snapshot fails restore rather than silently choosing an older one. Restore does
not undo source Git changes or change the Zellij executable. A binary directory
outside the config is installed separately before publication and survives a
config restore. If you select a binary directory inside the config, setup stages
those helpers with the config. They follow the same backup and restore history.

Malformed snapshot metadata or recovery journals stop the operation with a
diagnostic naming the file to inspect. Recovery also refuses a symlink in place
of its saved `tree/`. These cases leave the active config and recovery resources
untouched; review them before retrying instead of deleting the journal blindly.

Setup, restore and `configure` writes/resets share a lock beside the physical
config directory, so a concurrent setup cannot discard newly saved preferences.
The parent directory must be writable. Contending commands fail promptly with
the lock path and a retry instruction; retry after the other command completes.
Read-only preference display and dry runs create no locks. Refresh copied launcher
helpers after updating the checkout so both commands use the current protocol.
This coordination does not cover manual editor writes or Git operations.

Lock files can remain after successful commands. The OS lock is released when
its owning process closes the file or exits; a leftover lock filename alone
does not mean setup is still running. Busy locks fail promptly rather than
waiting. Do not delete lock files to bypass a running helper.

Runtime plugin/config/layout generations under the launcher state directory are
not setup backups. They are retained without automatic garbage collection;
deleting them can affect running sessions or saved sessions that reference them.

## Session recovery, clipboard and terminal behavior

`session_serialization true` saves the session structure once per minute.
`serialize_pane_viewport false` keeps restored screens clean; the similarly
named `pane_viewport_serialization` is not the parser key. Use
`zj attach --create project` with your actual session name after a crash/reboot.
Plain `zellij` can create a fresh session instead of resurrecting the saved one.

Restored applications may have no shell beneath them; the extra `shell` tab
helps keep the session alive after an editor exits. This is not a substitute for
an editor session plugin or backups of unsaved work. Verify crash/reboot recovery
in your own environment rather than inferring it from config parser success.
The `minimal` layout has one tab and does not provide the extra safety shell.

The shared layouts inherit the launch directory and Zellij's shell selection;
they do not choose an editor or auto-launch development tools. Scroll-mode
editing needs a usable `EDITOR`/`VISUAL` environment choice or an explicit
`scrollback_editor` in KDL. Local preferences do not install those applications
or supply editor/shell command strings.

Clipboard copy defaults to OSC52 so it can work through SSH. Terminal support
still matters; the commented `pbcopy`, `wl-copy`, `xclip` and `clip.exe` examples
are platform-specific alternatives. Mouse, notifications, font glyphs and
clipboard behavior need the [on-machine checklist](../cheatsheets/verification-checklist.html).

## Validation and debugging

Full `./check.sh` requires Zellij and checks the required file inventory, active
KDL pins, exact bundled hashes, license notices, generated references, HTML
structure and Python syntax. It then parses the actual config, all layout/swap
pairs, both portable/classic preference presets and example theme. With local
preferences it also validates a rendered temporary tree. `--static` explicitly
omits the real-binary phase.
Read/checksum errors fail validation. The staged git hook also fails if its
checker is missing and prints the actual diagnostic output.

```sh
zellij --config-dir . setup --check
zellij --config-dir . --layout dev setup --check
python3 -m unittest discover -s tests -v
```

These checks have different scopes:

| Check | What it establishes |
| --- | --- |
| `configure --dry-run` | Preference schema and helper KDL syntax; no Zellij execution or downloads |
| `install --dry-run` | Normalized target plan; it does not fetch artifacts or validate a staged install |
| `check --static` | Repository inventory, pins and both copies of bundled WASM, generated references, local links including guide headings and HTML IDs, helper KDL/HTML/Python checks |
| `check` / `./check.sh` | Static checks plus real Zellij config, preset, layout/swap and theme parsing |
| `python3 -m unittest discover -s tests -v` | The separate regression suite; unavailable native tools cause explicit skips |

The staged pre-commit hook runs the repository check against exported staged
files, not the working tree. It does not run the entire regression or lint suite.
CI additionally runs Markdown lint, ShellCheck, Ruff, actionlint and HTML Tidy.
To reproduce those development checks, install the locked tools and run:

```sh
python3 -m pip install --only-binary=:all: --require-hashes -r requirements-dev.txt
npm ci --ignore-scripts --no-audit --no-fund
npm run lint:markdown
python3 -m ruff check tools tests plugin-sources
shellcheck -s sh setup.sh check.sh hooks/pre-commit launcher/zj
python3 tools/lint_workflow.py
```

ShellCheck and HTML Tidy are external development tools. The workflow's HTML
step runs `tidy -q -e` for each cheatsheet and accepts warning-only status 1.
The pinned actionlint downloader is Linux AMD64-specific and uses the network;
other platforms can use an appropriate separately installed actionlint binary.
See `.github/workflows/check.yml` for the exact commands and native CI matrix.

Zellij can silently ignore unknown option names, so parser success is not proof
that an arbitrary new option works. Compare it with the version's official
options/source. Likewise, parsing does not prove interactive recovery, permission
prompts or terminal rendering. See [the audit resolution map](../docs/AUDIT_FIXES.md)
for executable regressions and the remaining native/interactive boundaries.
