# Everyday workflows

[Home](../README.md) · [Install](INSTALL.md) · [Keys](#keys-you-will-use-most) ·
[Reattach](#return-to-your-workspace) · [Offline](#start-without-a-network-connection)

## First launch

[Install and verify the launcher](INSTALL.md#4-verify-and-start) first.
Use `zj` on Linux, WSL and macOS. On native Windows, use `zj.cmd`
in PowerShell or Command Prompt wherever you see `zj`.

## Work on a project

Open a terminal in the project folder. For a new workspace, pick an unused
name and a layout. For example, `zj -s myproject -n dev` starts the development
layout. Each pane opens a shell in your launch directory.

| Layout | What opens | Try it |
| --- | --- | --- |
| `default` | A `main` tab, a separate `shell` tab and a compact bar | `zj -s project -n default` |
| `dev` | `code` with a large editor pane and a smaller shell, `git`, and a split `logs` tab | `zj -s myproject -n dev` |
| `minimal` | One shell and a compact bar | `zj -s scratch -n minimal` |
| `zjstatus` | The two default tabs with a [richer status bar](GENERALIZATION.md#timezones-and-optional-commands) | `zj -s dashboard -n zjstatus` |

Run your own editor, Git tools and log watcher in the panes. The pane labels
describe their intended use. The session name is independent of the tab names.
Use `-n` to start fresh. Inside a session, `zj --layout dev` adds the
layout’s tabs to that session.

## Keys you will use most

Start in **NORMAL** mode. Press the Ctrl combination, release it, then press
the next key. Press **Esc** to leave Pane or Tab mode.

| Task | Keys |
| --- | --- |
| Split right or below | **Ctrl+p**, then **r** or **d** |
| Focus a neighbor | **Alt+arrow** |
| Toggle fullscreen or pane frames | **Ctrl+p**, then **f** or **z** |
| Select a tab by number | **Ctrl+t**, then **1** through **9** |
| Create a tab | **Ctrl+t**, then **n** |
| Cycle pane arrangements | **Alt+[** or **Alt+]** |
| Search files and their contents with Monocle | **Ctrl+o**, then **m** |
| Open keybinding settings | **Ctrl+o**, then **h** |
| Pass shortcuts through to the application | **F12** to lock, **F12** again to unlock |
| Detach and keep programs running | **Ctrl+o**, then **d** |

Both presets leave **Ctrl+g** available to applications. Some keyboards
require **Fn+F12**. See the [printable shortcut sheet](../cheatsheets/zellij-cheatsheet.html)
or [troubleshoot Windows key reports](TROUBLESHOOTING.md#ctrl-keys-print-keyboard-reports-in-a-windows-console).

## Close several panes

**Save your work first.** Closing a group stops the selected programs immediately.

1. Mark the focused pane with **Alt+p**. Move with **Alt+arrows** and repeat.
   You can select across tabs. **Alt+left-click** toggles a pane and
   **Alt+left-drag** adds panes if your terminal forwards modified clicks.
2. Check the count in **Multiple Pane Select**.
3. Press **c** to close the marked panes or **Esc** to clear the marks.

## Return to your workspace

| Goal | Command |
| --- | --- |
| Find the session name | `zj list-sessions` |
| Reattach to a running session | `zj attach myproject` |
| Attach, recover a saved session or create one if missing | `zj attach --create myproject` |

A new session created by `attach --create` uses your configured default layout.
An earlier `-n dev` applies only to that launch. After a reboot, check
[what Zellij can recover](CONFIGURATION.md#session-recovery-clipboard-and-terminal-behavior).
For a blank strip at the screen edge, [check for a smaller attached client](TROUBLESHOOTING.md#blank-border-after-reattaching-a-nested-session).

To leave programs running, **detach**. To quit, save work, then press
**Ctrl+o**, then **q**. The default dialog accepts **y** to quit or **n**
or **Esc** to cancel. Quitting the last client stops the session. The optional
[native dialog](QUIT_CONFIRMATION.md#maintenance-and-native-alternatives)
can end it for everyone.

## Save personal choices

[Preview and save a layout, theme or clock](GENERALIZATION.md#save-choices-outside-shared-kdl)
or [change the quit prompt](QUIT_CONFIRMATION.md#choose-a-display-style).
Start a new session through `zj` to apply changes. Reattaching keeps the
running session’s settings.

## Start without a network connection

Install Zellij and Python first. Keep the checkout including `plugins/` and
allow the launcher to write its [private state](GENERALIZATION.md#executables-and-paths).
`ZJ_OFFLINE` skips startup downloads and update checks. It still verifies
managed plugins. Applications in panes can use the network.

| Shell | Start a session | Return to normal |
| --- | --- | --- |
| Bash, zsh or fish | `env ZJ_OFFLINE=1 zj -s offline-work -n default` | Applies to this launch only |
| PowerShell | Run `$env:ZJ_OFFLINE = '1'` then `zj.cmd -s offline-work -n default` | After detaching, run `Remove-Item Env:ZJ_OFFLINE` |
| Command Prompt | Run `set "ZJ_OFFLINE=1"` then `zj.cmd -s offline-work -n default` | After detaching, run `set "ZJ_OFFLINE="` |

Clear the variable in the same terminal. Any nonempty value enables offline
mode, including `0` or `false`. To skip only notices, see [update checks](CONFIGURATION.md#update-notices).
