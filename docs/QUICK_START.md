# Quick start: everyday workflows

Start with a named workspace, run your own tools, then detach and return later.
These examples use the shared defaults and the Zellij version pinned in
[VERSIONS.md](../VERSIONS.md).

## First launch

Follow the [installation instructions for your shell](INSTALL.md)
to start the `project` session. You should see `main` and `shell` tabs. Press
**Ctrl+o**, then **d** to detach before continuing in your original terminal.

Use **`zj.cmd`** for the Windows examples below, including in PowerShell.

## Work on a project

In your terminal, change to your actual project directory before starting.
For example, replace the path and choose an unused session name:

```sh
cd /path/to/your/project
zj -s myproject -n dev
```

In PowerShell, use `Set-Location C:\path\to\your\project` and
`zj.cmd -s myproject -n dev` instead. New layout panes inherit the launch directory.

The `dev` layout opens `code`, `git` and `logs` tabs. Run your editor in the large
`code` pane, builds/tests in its smaller shell, Git commands in `git`, and your
own log/watch command in `logs`. No editor, Git interface or log watcher starts
automatically.

Choose the layout when **creating** a workspace with `-s NAME -n LAYOUT`:

| Layout | Good for |
| --- | --- |
| `default` | General work: `main` and a separate `shell` tab, compact bar |
| `dev` | Development: `code`, `git` and `logs` tabs with shell panes |
| `minimal` | One shell with a compact bar: `zj -s scratch -n minimal` |
| `zjstatus` | Two tabs with a richer status bar; [save this preference](#save-personal-choices) to coordinate frames |

`--layout` / `-l` can add tabs to an existing session; use `-n` for a fresh named
workspace. Session names are independent of tab names.

## Keys you will use most

Press the Ctrl combination, release it, then press the next key. Start in NORMAL
mode. Press `Esc` to leave Pane or Tab mode when done.

| Task | Keys |
| --- | --- |
| Split right / below | `Ctrl+p`, then `r` / `d` |
| Focus another pane | `Ctrl+p`, then an arrow key |
| Toggle pane fullscreen | `Ctrl+p`, then `f` |
| Select tab 1, 2 or 3 | `Ctrl+t`, then `1`, `2` or `3` |
| Create a tab | `Ctrl+t`, then `n` |
| Mark/unmark a pane | `Alt+p` |
| Pass shortcuts through to your application | `F12` to lock; `F12` again to unlock |
| Open keybinding help | `Ctrl+o`, then `h` |
| Leave the workspace running | `Ctrl+o`, then `d` |

Both presets use **F12**, leaving Ctrl+g available to Neovim and other applications.
If your keyboard requires it, press Fn+F12. If Ctrl+o / Ctrl+p print
`[111;5u` / `[112;5u` on Windows, check NORMAL mode and use Windows Terminal;
see [keyboard troubleshooting](CONFIGURATION.md#ctrl-keys-print-keyboard-reports-in-a-windows-console).

## Close several panes

Mark the focused pane with **Alt+p**, move with **Alt+arrows**, then mark others
with Alt+p. You can also **Alt+left-click** panes to mark/unmark them.

The **Multiple Pane Select** overlay shows the selected count and group actions.
Review it, then press **c** to close those panes immediately, or **Esc**
to cancel and clear marks. Save work first: closing panes stops their programs.
This uses Zellij's built-in visual grouping; no extra picker plugin is needed.

## Return to your workspace

After detaching, or from another terminal on the same machine:

```sh
zj list-sessions
zj attach myproject
```

If a reattached nested session has a blank strip along its border, check for a
smaller client still attached inside its parent. From the **reattached inner
session**, press **Ctrl+o → w → Ctrl+x → Esc** to open the session manager,
disconnect the other clients and close the manager. This restores the space
while keeping the session's programs and the parent session running.

**Ctrl+x disconnects all other clients of the inner session**, including any
collaborators. Use it only when that is intended. See the
[nested-session recovery steps](TROUBLESHOOTING.md#blank-border-after-reattaching-a-nested-session).

Use `zj attach --create myproject` to attach, resurrect or create it as needed.
When no running or recoverable session exists, creation uses your configured
default layout; an earlier `-n dev` command does not change that default. Saved
sessions can retain their previous structure after a restart; see
[recovery limits](CONFIGURATION.md#session-recovery-clipboard-and-terminal-behavior).

With the default settings, save your work, then press **Ctrl+o, then q** to quit.
The **Quit Zellij?** dialog
requires `y`; `n` or `Esc` cancels, and Enter does not confirm. On first use, grant
its `ChangeApplicationState` permission, then answer the separate quit question.
The current client closes; the session and its programs stop only if no other
active clients remain. `Ctrl+q` is unbound. Detach with `Ctrl+o, d` when you want
programs to keep running. See the [confirmation guide](QUIT_CONFIRMATION.md).

Prefer a single confirmation line above the status bar? From the checkout, run
`python3 tools/manage.py configure --config-dir . --quit-confirmation status`
(`python` on Windows), then start a fresh `zj` session. Use `popup` to restore the
default dialog. Status mode additionally asks for `ReadApplicationState` so it
can position the line; approving permissions still does not confirm Quit.

If you opt into the [native dialog](QUIT_CONFIRMATION.md#maintenance-and-native-alternatives),
**Quit ends the session for everyone attached**. Choose Detach to keep programs
running.

## Save personal choices

For example, adopt the richer status bar with its UTC clock. These commands
assume a direct clone. For a separate deployment,
[target the deployed folder](GENERALIZATION.md#save-choices-outside-shared-kdl)
from your source checkout. Start a fresh session with an unused name.

```sh
cd "$HOME/.config/zellij"
python3 tools/manage.py configure --config-dir . --layout zjstatus --timezone UTC --dry-run
python3 tools/manage.py configure --config-dir . --layout zjstatus --timezone UTC
./launcher/zj --config-dir . -s status-demo
```

Windows equivalents, also from the checkout:

```powershell
Set-Location "$env:APPDATA\Zellij\config"
python tools/manage.py configure --config-dir . --layout zjstatus --timezone UTC --dry-run
python tools/manage.py configure --config-dir . --layout zjstatus --timezone UTC
.\launcher\zj.cmd --config-dir . -s status-demo
```

This saves gitignored `.zellij-config-local.json` and coordinates pane frames
for zjstatus. Click the bar to focus its one-line permission prompt. The
plugin asks for `RunCommands` even with the Git widget off by default. If
you prefer to avoid that permission, keep the built-in bar in the default layout.

Preferences apply through `zj` to **new sessions**. Reattaching keeps the existing
session's settings, and plain `zellij` ignores the local JSON. This command
selects a complete preference preset plus overrides; see
[all choices](GENERALIZATION.md#save-choices-outside-shared-kdl), including other
timezones, the classic workflow and `--reset` to remove local preferences.

## Start without a network connection

Use `ZJ_OFFLINE` when you want to open your workspace without waiting for a
download. At startup, `zj` skips plugin downloads and update checks. It checks
the local plugin files against their expected checksums and uses a saved copy
or the one shipped in the repository. Programs you run in panes can still use
the network.

Before you disconnect, install Zellij and Python 3.10+ and keep the whole config
checkout, including `plugins/`. The launcher needs permission to write its
local files. Choose an unused session name for the examples below.

### Bash, zsh and fish

Run this in your terminal on Linux or macOS:

```sh
env ZJ_OFFLINE=1 zj -s offline-work -n default
```

This sets the option for one launch. The next time you start `zj` from the
original terminal, it uses your usual settings.

### Windows Command Prompt

```bat
set "ZJ_OFFLINE=1"
zj.cmd -s offline-work -n default
```

After detaching, run `set "ZJ_OFFLINE="` in the same Command Prompt to clear it.

### Windows PowerShell

```powershell
$env:ZJ_OFFLINE = '1'
zj.cmd -s offline-work -n default
```

After detaching, run `Remove-Item Env:ZJ_OFFLINE` in the same PowerShell window
to clear it. Both Windows examples use the CMD launcher, which also works when
PowerShell scripts are disabled.

**To turn offline mode off, clear the variable.** Any nonempty value enables
it, including `0` and `false`. Once cleared, the next launch can download
plugins and check for updates again.
