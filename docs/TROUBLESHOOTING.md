# Troubleshooting

[Home](../README.md) · [Install](INSTALL.md) · [Config reference](CONFIGURATION.md) ·
[Terminal checklist](../cheatsheets/verification-checklist.html)

From a new terminal outside Zellij, check **which launcher and executable
you’re using**. A repository update can leave an older binary, copied launcher
or running session in use.

- [ ] Run `zj doctor`. **Source config** and **Layout source directory**
  should point to the files you intended to use. If PowerShell blocks
  `zj.ps1`, try `zj.cmd doctor` and [update the launcher](INSTALL.md#windows-powershell-says-scripts-are-disabled).
- [ ] Compare `zj --version` with `zellij --version`. They should agree unless
  you deliberately [selected another executable](GENERALIZATION.md#executables-and-paths).
- [ ] After each fix, repeat the failing action in a fresh session. In WSL,
  run the Linux commands inside your distribution.

| Symptom | Where to start |
| --- | --- |
| Command missing, wrong executable or old launcher | [Compare command paths](MIGRATE.md#1-find-the-active-commands) |
| PowerShell blocks `zj.ps1` | [Update the launcher](INSTALL.md#windows-powershell-says-scripts-are-disabled) |
| Zellij rejects `doctor` | [Check the launcher](#zellij-reports-an-unrecognized-doctor-subcommand) |
| Edits have no effect | [Check the selected files and session](#settings-have-no-effect) |
| Ctrl keys print numbers | [Windows terminal input](#ctrl-keys-print-keyboard-reports-in-a-windows-console) |
| A color code appears at the prompt | [Fish and terminal replies](#rgb-text-at-the-fish-prompt) |
| Copy fails locally or over SSH | [Clipboard support](#copying-text-does-nothing) |
| Screen has a blank strip after reattaching | [Check other clients](#blank-border-after-reattaching-a-nested-session) |
| Monocle crashes on mouse movement | [Check the plugin build](#monocle-payload-error) |
| Status bar or quit prompt looks wrong | [Plugin prompts](#plugin-prompts) |

## Zellij reports an unrecognized doctor subcommand

The launcher handles `doctor` before starting Zellij. An old launcher can
forward it to Zellij instead. [Run the Git copy directly](MIGRATE.md#1-find-the-active-commands).
If that works, [put it first on PATH](MIGRATE.md#4-make-the-checkout-launcher-the-default).
Verify the result in a new terminal before [removing old copies](MIGRATE.md#6-uninstall-old-manual-copies).

## Settings have no effect

- [ ] Check **Source config** and **Layout source directory** in `zj doctor`.
  [File selectors](CONFIGURATION.md#config-directory-selection) can override
  the directory you chose. A generated **Effective layout directory** is
  normal with local preferences.
- [ ] Start a **new** session using an unused name. Plain `zellij` ignores local
  JSON. Reattaching keeps the session’s original settings. To test a saved
  default layout, omit `-n`. To test the rendered clock, use `-n zjstatus`
  instead of a path to a layout file. Look for the saved layout or clock.
- [ ] [Inspect explicit preferences](GENERALIZATION.md#how-overrides-work) and
  [refresh any deployed copy or standalone launcher](INSTALL.md#update-the-checkout).
  The saved JSON should sit beside the **Source config** reported above.
  If setup reports a lock or a damaged snapshot, [check recovery guidance](CONFIGURATION.md#deployment-snapshots-and-locks).

## Ctrl keys print keyboard reports in a Windows console

If **Ctrl+o** prints `[111;5u` or **Ctrl+p** prints `[112;5u`, check the bar.
In **LOCKED**, press **F12** to unlock, or **Ctrl+g** if you chose that key.

If this happens in **NORMAL**, open **Windows Terminal** and select the same
PowerShell profile. Compare the same checkout in both hosts. From its root,
run these commands with an unused session name.

```powershell
.\launcher\zj.cmd --version
.\launcher\zj.cmd --config .\config.kdl --config-dir . -s keyboard-test -n minimal
```

- [ ] Press **Ctrl+o**, then **Esc**. The bar should enter Session mode and return to NORMAL.
- [ ] Press **Ctrl+p**, then **Esc**. Expect Pane mode, then NORMAL, with no extra text in the shell.

If it still prints characters, record the terminal
host, Zellij version and whether you use native Windows or WSL. See the
[upstream input report](https://github.com/zellij-org/zellij/issues/5017).

## RGB text at the Fish prompt

If you see text such as `11;rgb:2e2e/3434/4040`, press **Ctrl+u** to clear
the command line. That text is a terminal reply about the background color.

Zellij 0.46.1 includes the [startup query fix](https://github.com/zellij-org/zellij/pull/5655)
for [an issue seen on 0.45.1](https://github.com/zellij-org/zellij/issues/5566).
Check `zj --version` and [update the selected executable](INSTALL.md#update-or-revert-zellij)
if needed. If it persists, record `fish --version`, the terminal version and
whether it happens in a fresh session outside any other multiplexer.

## Copying text does nothing

- [ ] Select a short test phrase in a local pane. Paste into another app.
  The exact phrase should appear. If it doesn’t, check the local terminal’s
  OSC 52 permission and [copy settings](CONFIGURATION.md#session-recovery-clipboard-and-terminal-behavior).
- [ ] Repeat over SSH with a different phrase. It should paste on your local
  machine. If only this step fails, check any intervening multiplexer.

A remote clipboard utility usually writes
to the remote machine’s clipboard. See the [local and SSH checks](../cheatsheets/verification-checklist.html#item-1)
and the optional `copy_command` examples in [config.kdl](../config.kdl).

## Blank border after reattaching a nested session

A smaller client can still be attached inside a detached parent session.
Zellij sizes a shared tab to the smallest client viewing it. From the
reattached inner session, run `zj action list-clients`. From outside Zellij,
use `zj --session inner action list-clients` with your actual session name.

To remove just the nested client, return to the parent, focus the inner
session and detach that client. To disconnect **all other clients**, including
collaborators, use the following steps from the larger inner attachment.

- [ ] Press **Ctrl+o**, then **w**. Check the session manager and confirm
  it is safe to disconnect everyone else. Press **Esc** if unsure.
- [ ] Press **Ctrl+x**, then **Esc**. Run `zj action list-clients` again.
  Only your current client should remain and the tab can expand.

The parent session and the inner session’s programs keep running. See [upstream issue #5624](https://github.com/zellij-org/zellij/issues/5624).

## Monocle payload error

If moving the pointer into Monocle produces `<NO PAYLOAD>`, `PanicHookInfo`
or `ERROR IN PLUGIN`, [update the checkout and any installed copies](INSTALL.md#update-the-checkout).
Start a **fresh** session through `zj`. Open Monocle with **Ctrl+o**, then **m**
and [test search and mouse input](../cheatsheets/verification-checklist.html#item-14).

- [ ] Search for a known file. Move the pointer over the results, scroll
  and type again. Results should still update without a plugin error.

The old upstream WASM could crash on newer mouse events. The
[compatibility build](../plugin-sources/monocle/README.md) uses a different
artifact location. Keep the cache. In an older session, keep the pointer
outside the popup and search with the keyboard until you can switch.

## Plugin prompts

- **zjstatus** — Click the bar to focus the one-line permission prompt.
  [Review what it requests](CONFIGURATION.md#plugins-and-permissions).
  For competing frames, press **Ctrl+p**, then **z**, or
  [save the layout preference](GENERALIZATION.md#timezones-and-optional-commands).
- **Quit** — Permission approval leaves the quit question unanswered.
  If the question is clipped, enlarge the terminal or cancel with **Esc**.
  [Compare space requirements and keys](QUIT_CONFIRMATION.md#choose-a-display-style).
