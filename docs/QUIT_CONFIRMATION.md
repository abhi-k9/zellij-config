# Quit confirmation

[Home](../README.md) · [Preferences](GENERALIZATION.md) ·
[Change the prompt](#choose-a-display-style) · [Native dialog](#maintenance-and-native-alternatives)

**To leave your programs running, press Ctrl+o, then d to detach.**
To quit, save your work and press **Ctrl+o**, then **q**. The default
**Quit Zellij?** dialog accepts an unmodified **y** to confirm.
**n** or **Esc** cancels. Enter and modified **y** keys leave it open.

## What quitting means

- **Popup or status** closes your client. If it was the last active client,
  the session ends and its programs stop. Other connected clients keep working.
- **Native** offers a session-wide Quit. **Choosing Quit ends the session for
  everyone attached.** Choose Detach to keep programs running.

The plugin guards this keybinding only. Closing a pane, tab or group, exiting
a shell, invoking a separate Quit binding or killing a session bypasses it.
The shared config leaves **Ctrl+q** unbound.

## Choose a display style

| Style | Display | Minimum space | Plugin permissions |
| --- | --- | --- | --- |
| `popup` (default) | Floating question | 26 columns and 3 content rows | `ChangeApplicationState` |
| `status` | One line above the bottom bar | 36 columns and 1 content row | `ChangeApplicationState` and `ReadApplicationState` |
| `native` | Zellij’s built-in [session dialog](#maintenance-and-native-alternatives) | Managed by Zellij | None for the quit prompt |

To try the status line, run the commands from the checkout. For a separate
deployment, [select the deployed folder](GENERALIZATION.md#save-choices-outside-shared-kdl).
Use an unused session name. To preview first, append `--dry-run` to the
first command. Check that `Would write` names the intended config folder.

**Linux, WSL or macOS**

```sh
python3 tools/manage.py configure --config-dir . --quit-confirmation status
./launcher/zj --config-dir . -s confirmation-demo -n minimal
```

**Windows PowerShell or Command Prompt**

```bat
py -3 tools/manage.py configure --config-dir . --quit-confirmation status
.\launcher\zj.cmd --config-dir . -s confirmation-demo -n minimal
```

**Test safely by canceling**

- [ ] The first command prints `Saved` and the preferences file path.
  The file should contain `"quit_confirmation": "status"`.
- [ ] In `confirmation-demo` press **Ctrl+o**, then **q**. After any
  [permission prompt](#permissions-and-small-terminals), look for
  **Quit Zellij?** on one line above the bar.
- [ ] Press **Esc** at the quit question. The line should disappear and the
  same shell should still accept input. Detach with **Ctrl+o**, then **d**.

To return to the default, repeat the first command with `popup` in place of
`status`. In a new session, the question should float over your panes.
[Refresh older copies](INSTALL.md#update-the-checkout) if a helper rejects the option.

### Permissions and small terminals

Zellij may ask for permission on first use or after switching styles. Approving
a permission **does not confirm Quit**. Wait for the separate question.
Denying permission closes the plugin and leaves the session running.

Both styles can invoke client Quit. Status also reads geometry to keep the
line above the bar, or on the last row when there is no bar. It temporarily
covers one row without resizing tiled panes. Neither style executes commands
or requests network or filesystem access.

If the question and answer keys cannot fit, confirmation is disabled.
Enlarge the terminal or cancel. If Zellij saved the layout with the question
open, the dialog may reappear on recovery. It never reuses a previous answer.

### Plain Zellij

Plain `zellij` ignores local JSON. To change the plugin’s style in your own
KDL, edit the existing `display_style` child of `confirm-quit` in
[config.kdl](../config.kdl). Keep the pinned location.

```kdl
display_style "status"
```

Use `popup` or omit the setting for the default. An invalid style disables
confirmation. A saved `zj` preference takes precedence when using the launcher.

## Maintenance and native alternatives

To use Zellij’s own dialog, select `--quit-confirmation native` with the
[commands above](#choose-a-display-style). This requires stable Zellij 0.46
or newer and the managed Session-mode `q` binding. The launcher renders
the native `Quit` action with `on_quit "ask_quit"`.

- [ ] In a fresh session press **Ctrl+o**, then **q**. Look for Zellij’s
  **Close this window?** dialog with **Detach** and **Quit** choices.
  Press **Esc** to test cancellation.
  Your session should remain open.

Use the arrows and Enter to choose. **Quit ends the session for all
clients.** To return to client-only Quit, select `popup` or `status`
and start a new session.

## Rebuild and publish the dialog

The [plugin source and build notes](../plugin-sources/confirm-quit/README.md)
cover the adaptation and permissions. Maintainers should follow the
[shared build and publication steps](CONTRIBUTING.md#rebuild-and-publish-a-bundled-plugin)
and [test both display styles](../cheatsheets/verification-checklist.html#item-13).
