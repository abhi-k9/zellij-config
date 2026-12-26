# Everyday workflows

[Home](../README.md) · [Install](INSTALL.md) · [Keys](#keys-you-will-use-most) ·
[Reattach](#return-to-your-workspace) · [Offline](#start-without-a-network-connection)

## First launch

[Install and verify the launcher](INSTALL.md#4-verify-and-start) first.
Use `zj` in all examples. PowerShell and Command Prompt run `zj.cmd` automatically.

- [ ] Run `zj layouts`. In a fresh checkout expect `default`, `dev`,
  `minimal` and `zjstatus`. A personal layout file also appears here.
- [ ] Run `zj config`. Check the selected layout, theme and unlock key.
  With the shared defaults these are `default`, `catppuccin-mocha` and `F12`.
- [ ] Run `zj doctor -n dev`. Expect the native parser to accept the
  source config and layout. These inspection commands leave your settings alone.

## Work on a project

Open a terminal in the project folder. For a new workspace, pick an unused
name and a layout. For example, `zj -s myproject -n dev` starts the development
layout. Each pane opens a shell in your launch directory.

| Layout | What opens | Try it |
| --- | --- | --- |
| `default` | A `main` tab, a separate `shell` tab and a compact bar | `zj -s project -n default` |
| `dev` | `code` with a large editor pane and a smaller shell, `git`, and a split `logs` tab | `zj -s myproject -n dev` |
| `minimal` | One shell and a compact bar | `zj -s scratch -n minimal` |
| `zjstatus` | The two default tabs with [numbered tabs and mode hints](ZJSTATUS.md) | `zj -s dashboard -n zjstatus` |

- [ ] Run one command from the table. The tab names and pane arrangement
  should match its **What opens** column. Pane labels describe where to run
  your own tools. An empty shell in the editor pane is expected.
- [ ] Check the working directory with `pwd` (Command Prompt `cd`). It should
  be your project folder unless your shell changes it on startup.

Use `-n` to start fresh. Inside a session, `zj --layout dev` adds the
layout’s tabs to that session. If your terminal intercepts **Alt+]**,
run `zellij action next-swap-layout` inside a tab with several panes.

## Keys you will use most

Start in **NORMAL** mode. Press the Ctrl combination, release it, then press
the next key. Press **Esc** to leave Pane or Tab mode.

<!-- shortcuts:start -->

| Task | Keys from Normal |
| --- | --- |
| Search key bindings | **Alt+/** |
| Lock or unlock input | **F12** |
| Focus right or next tab at edge | **Alt+l** |
| Next pane arrangement | **Alt+]** |
| Split right | **Ctrl+p**, then **r** |
| Split below | **Ctrl+p**, then **d** |
| Close focused pane | **Ctrl+p**, then **x** |
| Toggle fullscreen | **Ctrl+p**, then **f** |
| Show or hide bars across tabs | **Ctrl+p**, then **Shift+z** |
| Create a new tab | **Ctrl+t**, then **n** |
| Close tab and all its contents | **Ctrl+t**, then **x** |
| Rename tab | **Ctrl+t**, then **r** |
| Toggle synchronized input to all panes | **Ctrl+t**, then **s** |
| Select tab 1 | **Ctrl+t**, then **1** |
| Open Key bindings | **Ctrl+o**, then **h** |
| Detach and leave programs running | **Ctrl+o**, then **d** |
| Switch or resurrect a session | **Ctrl+o**, then **w** |
| Open quit dialog for everyone (Esc cancels) | **Ctrl+o**, then **q** |
| Search scrollback (type query, press Enter) | **Ctrl+s**, then **s** |

<!-- shortcuts:end -->

Both presets leave **Ctrl+g** available to applications. Some keyboards
require **Fn+F12**. See the [printable shortcut sheet](../cheatsheets/zellij-cheatsheet.html)
or [troubleshoot Windows key reports](TROUBLESHOOTING.md#ctrl-keys-print-keyboard-reports-in-a-windows-console).

## Find a shortcut

**From any shell**, run `zj keys close pane`. Expect **Ctrl+p**, then **x**
and the tmux-compatible **Ctrl+b**, then **x**. Both close the focused pane.
Closing the last pane also closes its tab. To close an entire tab, search
for `zj keys close tab`. **Ctrl+t**, then **x** closes every pane in that tab.
Use `zj keys` for common actions. These searches work in the shell and
the [offline sheet](../cheatsheets/zellij-cheatsheet.html).

| Try in a shell | Expected result |
| --- | --- |
| `zj keys ctrl t x` | Close the tab and its panes. The letter x is a key, so “next tab” stays out of the results. |
| `zj keys go to tab 9` | Press **Ctrl+t**, then **9**. Use 1 through 9 for numbered tabs. |
| `zj keys Ctrl+n h` | Expand left. Uppercase `H` (Shift+h) shrinks instead. |
| `zj keys maximize` | Fullscreen actions |
| `zj keys panes` | Pane commands |
| `zj keys F12` | Lock or unlock with the shared defaults. The CLI uses your local lock preference. |
| `zj keys Ctrl+q` | Why the key is unbound and how to quit or detach |

A search only displays instructions. The reference covers shared shortcuts
and the selected lock preference. Use the live list for personal remaps.

**Inside Zellij**, start in Normal. You can look up a key without running it.

- [ ] Press **Alt+/** or **Ctrl+o**, then **h**. Expect **Key bindings**.
  If your terminal intercepts Alt or sends a different symbol, use the
  second sequence. **Ctrl+o**, then **c** still opens all Settings.
- [ ] Press **/** and type `CloseTab`. Look for `Tab  x  CloseTab`,
  meaning **Ctrl+t**, then **x**. Use `CloseFocus` for a pane.
- [ ] Press **Esc** to clear the search, then **Esc** as needed to return
  to your shell. No settings need saving.

**In a browser**, open the [local shortcut sheet](../cheatsheets/zellij-cheatsheet.html).
Press **/** to search, pick a mode to narrow results and press **Esc** in
the search field to reset. Try `split`, `kill`, `maximize` or `Ctrl+p`.
The mode badge tells you what to press first. **Custom** marks this
config’s bindings. Printing includes every row even after filtering.

Watch the mode label as you enter **Ctrl+t** or **Ctrl+p**. The compact bar
shows the mode and tabs. The full built-in status bar also lists contextual
keys when space allows. **Esc** returns to Normal.

For files, try `zellij plugin --floating -- zellij:strider` inside a session.
Use your editor’s project search or, if installed, `fzf` for names and
`rg` for contents. Scrollback search covers text already in the pane.
Run project scripts directly in a shell or start them from a project layout.

## Close several panes

**Save your work first.** Closing a group stops the selected programs immediately.

- [ ] Mark the focused pane with **Alt+p**. Move with **Alt+arrows** and
  repeat. You can select across tabs. **Alt+left-click** toggles a pane and
  **Alt+left-drag** adds panes if your terminal forwards modified clicks.
- [ ] Compare the **Multiple Pane Select** count with the number you meant
  to close. If unsure, press **Esc**. The marks disappear and the panes stay open.
- [ ] To close the marked panes, press **c**. Check that the panes you
  meant to keep are still running.

## Name a tab or session

- [ ] Press **Ctrl+t**, then **r**. Type a short tab name such as `logs`
  and press **Enter**. The new name should appear on the bar. **Esc**
  undoes an edit before you confirm it.
- [ ] For a running workspace, **Ctrl+o**, then **r** renames the session.
  Check the new name in **Ctrl+o**, then **w** before detaching.
  Use that name when you reconnect.

Choose short labels you are comfortable sharing in screenshots. The optional
bar displays session and tab names. The optional Git widget can also reveal
your branch name.

## Return to your workspace

For a running session, try this round trip. Replace `myproject` with the
name you used at launch.

- [ ] Press **Ctrl+o**, then **d**. You return to the shell outside Zellij.
- [ ] Run `zj sessions` (short for `zj list-sessions`). Find your name and check it isn’t marked
  `EXITED`. If it’s missing, double-check the spelling before creating a session.
- [ ] Run `zj attach myproject`. Your tabs, panes and running programs
  should still be there.

To recover a saved session or create one if missing, run
`zj attach --create myproject`. This also attaches to a running session.
A new session created by `attach --create` uses your configured default layout.
An earlier `-n dev` applies only to that launch. After a reboot, check
[what Zellij can recover](CONFIGURATION.md#session-recovery-clipboard-and-terminal-behavior).
For a blank strip at the screen edge, [check for a smaller attached client](TROUBLESHOOTING.md#blank-border-after-reattaching-a-nested-session).

### Detach or quit

**Quit stops programs and ends the entire session for all attached clients.**
To leave only your own window, press **Ctrl+o**, then **d**.

- [ ] In a disposable session, press **Ctrl+o**, then **q**. Expect
  **Close this window?** with Quit selected. Leave **Always do this** off.
  Press **Esc**. You should be back in the session.
- [ ] Reopen the dialog. Use **Up** or **Down** to select **Detach** and
  press **Enter**. Reattach and check that your shell is still running.
- [ ] Once everyone has saved their work, choose **Quit** and press **Enter**.
  The session should disappear from the running list or show `EXITED`.

**Ctrl+q** is unbound. Closing the last pane, closing a tab and killing a
session can still stop programs without this dialog.

## Save personal choices

[Preview and save a layout, theme or clock](GENERALIZATION.md#save-choices-outside-shared-kdl).
Start a new session through `zj` to apply changes. Reattaching keeps the
running session’s settings.

## Start without a network connection

Install Zellij and Python first. For the optional bar, keep `plugins/zjstatus.wasm`
and allow the launcher to write its [private state](GENERALIZATION.md#executables-and-paths).
`ZJ_OFFLINE` skips startup downloads and update checks. It still verifies
zjstatus when needed. Plain `zellij` does not read this switch. Applications in panes can use the network.

| Shell | Start a session | Return to normal |
| --- | --- | --- |
| Bash, zsh or fish | `env ZJ_OFFLINE=1 zj -s offline-work -n default` | Applies to this launch only |
| PowerShell | Run `$env:ZJ_OFFLINE = '1'` then `zj -s offline-work -n default` | After detaching, run `Remove-Item Env:ZJ_OFFLINE` |
| Command Prompt | Run `set "ZJ_OFFLINE=1"` then `zj -s offline-work -n default` | After detaching, run `set "ZJ_OFFLINE="` |

- [ ] The session should open with `main` and `shell` without a plugin prompt.
  To test the optional offline copy, substitute `-n zjstatus` and
  [check the bar](CONFIGURATION.md#how-the-launcher-verifies-plugins).
- [ ] For an optional check, run `zj --check-updates` **inside the new session**.
  Expect `Plugin update checks are disabled by ZJ_OFFLINE.` Exit code `2`
  is normal for this check.
- [ ] Detach with **Ctrl+o**, then **d**. In the original terminal, follow
  **Return to normal**. Check `printenv ZJ_OFFLINE`, `$env:ZJ_OFFLINE`
  (PowerShell) or `set ZJ_OFFLINE` (Command Prompt). Expect no value or an
  “undefined” message. Any nonempty value, including `0` or `false`, keeps
  offline mode enabled.

Background notices are opt-in. See [update checks](CONFIGURATION.md#update-notices).
